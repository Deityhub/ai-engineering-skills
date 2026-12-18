#!/usr/bin/env python3
"""Run command-backed DAG steps concurrently, pausing at approval gates.

Used for parallel multi-agent decomposition within a lifecycle phase: every
node whose dependencies are satisfied is launched at once (bounded by
--max-parallel), so independent agents run concurrently instead of one-by-one.
Phase-level state, evidence, and gates are owned by lifecycle.py; this runner
executes an individual DAG with resume support and checkpoint pausing.

Execution semantics:
- All ready nodes launch together; completion is polled, not blocked on.
- Failure drains, it does not cancel: on the first failing node the runner stops
  launching new nodes, lets in-flight nodes finish and record their output, then
  marks the run failed with `failed_nodes`.
- A checkpoint node pauses the DAG until explicitly approved via
  --approve-checkpoint, but it never blocks independent ready nodes from
  launching; if only checkpoint(s) remain ready, the run waits.
- Dependency outputs are passed to each node through AGENT_INPUT_JSON (a JSON
  map of dependency id -> parsed stdout). Node stdout/stderr are captured to
  files under the runs directory and embedded in the state file.
- Launch plans are resolved before any node is started, and the loop is wrapped
  so interrupts or errors reap in-flight children and still persist state;
  completed nodes are never re-executed on resume.
- State is resumable: a state file from an older revision of this runner loads
  unchanged; entries from older runs that recorded a nonzero returncode are
  re-queued for retry. SIGTERM and SIGHUP are handled like interrupts so the
  cleanup and the state write always run.
"""

import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

POLL_SECONDS = 0.05
ESCALATE_AFTER_SECONDS = 5.0


def _terminate_group(proc: subprocess.Popen) -> None:
    """Terminate a node's whole process group; fall back to the direct child.

    Nodes launched with start_new_session own their group, so killpg also cleans
    up grandchildren (e.g. a daemon spawned by a node's shell). When the platform
    or launch options left the child in the runner's own group, terminate only
    the child so the runner never signals itself.
    """
    try:
        pgid = os.getpgid(proc.pid)
    except OSError:
        proc.terminate()
        return
    if pgid != proc.pid:
        proc.terminate()
        return
    try:
        os.killpg(pgid, signal.SIGTERM)
    except OSError:
        proc.terminate()


def _kill_group(proc: subprocess.Popen) -> None:
    """SIGKILL a node's group (or the child) after SIGTERM was ignored."""
    try:
        pgid = os.getpgid(proc.pid)
    except OSError:
        proc.kill()
        return
    if pgid != proc.pid:
        proc.kill()
        return
    try:
        os.killpg(pgid, signal.SIGKILL)
    except OSError:
        proc.kill()


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read JSON from {path}: {exc}") from exc


def validate_dag(dag: Any) -> Tuple[List[Dict[str, Any]], Dict[str, List[str]]]:
    if not isinstance(dag, dict) or not isinstance(dag.get("nodes"), list):
        raise ValueError("DAG must be a JSON object with a 'nodes' array")
    nodes = dag["nodes"]
    by_id: Dict[str, Dict[str, Any]] = {}
    dependencies: Dict[str, List[str]] = {}
    for node in nodes:
        if not isinstance(node, dict) or not isinstance(node.get("id"), str) or not node["id"]:
            raise ValueError("Every DAG node must have a non-empty string id")
        node_id = node["id"]
        if node_id in by_id:
            raise ValueError(f"Duplicate DAG node id: {node_id}")
        deps = node.get("dependencies", node.get("deps", []))
        if not isinstance(deps, list) or not all(isinstance(dep, str) for dep in deps):
            raise ValueError(f"Dependencies for {node_id} must be a list of node ids")
        by_id[node_id] = node
        dependencies[node_id] = deps
    for node_id, deps in dependencies.items():
        missing = [dep for dep in deps if dep not in by_id]
        if missing:
            raise ValueError(f"Unknown dependencies for {node_id}: {', '.join(missing)}")
    name_owner: Dict[str, str] = {}
    for node_id in sorted(by_id):
        name = _safe_name(node_id)
        if name in name_owner:
            raise ValueError(
                f"Node ids {name_owner[name]!r} and {node_id!r} sanitize to the same "
                f"run-file name {name!r}"
            )
        name_owner[name] = node_id
    remaining = set(by_id)
    completed = set()
    while remaining:
        ready = sorted(node_id for node_id in remaining if set(dependencies[node_id]) <= completed)
        if not ready:
            raise ValueError(f"DAG contains a cycle involving: {', '.join(sorted(remaining))}")
        completed.update(ready)
        remaining.difference_update(ready)
    return nodes, dependencies


def command_for(node: Dict[str, Any], agents_dir: Optional[Path]) -> List[str]:
    command = node.get("command")
    if command is None and agents_dir is not None:
        agent_type = node.get("agent_type", node.get("agent"))
        if isinstance(agent_type, str):
            agent_file = agents_dir / f"{agent_type}.json"
            if agent_file.is_file():
                definition = load_json(agent_file)
                command = definition.get("command") if isinstance(definition, dict) else None
    if not isinstance(command, list) or not command or not all(isinstance(part, str) for part in command):
        raise ValueError(f"Node {node['id']} needs a non-empty command array (or matching agent JSON)")
    return command


def _safe_name(node_id: str) -> str:
    return "".join(char if char.isalnum() or char in "-_." else "_" for char in node_id)


def _parse_output(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Execute command-backed DAG steps concurrently; checkpoint nodes require explicit approval."
    )
    parser.add_argument("--dag", required=True, type=Path, help="DAG JSON file")
    parser.add_argument("--agents-dir", type=Path, help="Directory of <agent_type>.json command definitions")
    parser.add_argument("--state", type=Path, help="Resume state file (defaults to <dag>.state.json)")
    parser.add_argument("--runs-dir", type=Path,
                        help="Directory for per-node stdout/stderr files (defaults to <dag>.runs)")
    parser.add_argument("--max-parallel", type=int, default=0,
                        help="Maximum nodes launched concurrently (0 = unbounded)")
    parser.add_argument("--approve-checkpoint", action="append", default=[], metavar="NODE",
                        help="Approve a checkpoint node; may be repeated")
    parser.add_argument("--output", type=Path, help="Write the final execution report to this file")
    args = parser.parse_args()

    try:
        if args.max_parallel < 0:
            raise ValueError("--max-parallel must be >= 0")
        dag = load_json(args.dag)
        nodes, dependencies = validate_dag(dag)
        dag_hash = hashlib.sha256(json.dumps(dag, sort_keys=True).encode("utf-8")).hexdigest()
        state_path = args.state or args.dag.with_suffix(args.dag.suffix + ".state.json")
        runs_dir = args.runs_dir or args.dag.with_suffix(args.dag.suffix + ".runs")
        if state_path.exists():
            state = load_json(state_path)
            if not isinstance(state, dict) or not isinstance(state.get("completed"), dict):
                raise ValueError(f"State file {state_path} has an invalid format")
            if state.get("dag_sha256") != dag_hash:
                raise ValueError(f"State file {state_path} belongs to a different DAG")
        else:
            state = {"dag_sha256": dag_hash, "completed": {}, "status": "running"}
        # Older runners recorded failed nodes in `completed` too; re-queue them so
        # a resumed run retries instead of trusting a failed node's output.
        for node_id in [nid for nid, entry in state["completed"].items()
                        if isinstance(entry, dict) and entry.get("returncode", 0) != 0]:
            state["completed"].pop(node_id, None)

        by_id = {node["id"]: node for node in nodes}
        unknown_approvals = sorted(set(args.approve_checkpoint) - set(by_id))
        if unknown_approvals:
            raise ValueError(f"Approvals refer to unknown nodes: {', '.join(unknown_approvals)}")
        approved = set(args.approve_checkpoint)
        completed: Dict[str, Any] = state["completed"]
        pending = set(by_id) - set(completed)
        runs_dir.mkdir(parents=True, exist_ok=True)
        inflight: Dict[str, Tuple[subprocess.Popen, float, Path, Path, List[str]]] = {}
        failed_nodes: List[str] = []
        failure: Optional[str] = None

        def _raise_interrupt(_signum, _frame):
            raise KeyboardInterrupt

        for _signame in ("SIGTERM", "SIGHUP"):
            _signum = getattr(signal, _signame, None)
            if _signum is not None:
                signal.signal(_signum, _raise_interrupt)

        try:
            while pending or inflight:
                launched = False
                waiting: List[str] = []
                if failure is None and pending:
                    ready = [node_id for node_id in sorted(pending)
                             if set(dependencies[node_id]) <= set(completed) and node_id not in inflight]
                    waiting = [node_id for node_id in ready
                               if by_id[node_id].get("checkpoint") and node_id not in approved]
                    launchable = [node_id for node_id in ready if node_id not in waiting]
                    if args.max_parallel:
                        launchable = launchable[:max(0, args.max_parallel - len(inflight))]
                    # Resolve every plan before launching, so a configuration error
                    # aborts before any node has side effects.
                    plans = []
                    for node_id in launchable:
                        node = by_id[node_id]
                        command = command_for(node, args.agents_dir)
                        env = os.environ.copy()
                        env["AGENT_INPUT_JSON"] = json.dumps(
                            {dep: completed[dep]["output"] for dep in dependencies[node_id]},
                            sort_keys=True,
                        )
                        plans.append((
                            node_id, command, env,
                            runs_dir / f"{_safe_name(node_id)}.stdout",
                            runs_dir / f"{_safe_name(node_id)}.stderr",
                        ))
                    for node_id, command, env, out_path, err_path in plans:
                        popen_kwargs = {}
                        if hasattr(os, "setsid"):
                            popen_kwargs["start_new_session"] = True
                        with out_path.open("wb") as out_handle, err_path.open("wb") as err_handle:
                            proc = subprocess.Popen(
                                command,
                                cwd=by_id[node_id].get("cwd"),
                                env=env,
                                stdout=out_handle,
                                stderr=err_handle,
                                **popen_kwargs,
                            )
                        inflight[node_id] = (proc, time.time(), out_path, err_path, command)
                        launched = True
                    if not launched and waiting and not inflight:
                        state["status"] = "awaiting_approval"
                        state["pending_checkpoint"] = waiting[0]
                        state.pop("failed_node", None)
                        state.pop("failed_nodes", None)
                        break

                for node_id in list(inflight):
                    proc, started_at, out_path, err_path, command = inflight[node_id]
                    if proc.poll() is None:
                        continue
                    returncode = proc.wait()
                    finished_at = time.time()
                    stdout = out_path.read_text(encoding="utf-8", errors="replace")
                    stderr = err_path.read_text(encoding="utf-8", errors="replace")
                    del inflight[node_id]
                    if returncode != 0:
                        failed_nodes.append(node_id)
                        if failure is None:
                            failure = node_id
                        # Failed nodes stay pending so a resumed run retries them.
                    else:
                        completed[node_id] = {
                            "command": command,
                            "returncode": returncode,
                            "stdout": stdout,
                            "stderr": stderr,
                            "output": _parse_output(stdout),
                            "started_at": started_at,
                            "finished_at": finished_at,
                            "duration_s": round(finished_at - started_at, 3),
                            "stdout_file": str(out_path),
                            "stderr_file": str(err_path),
                        }
                        pending.discard(node_id)

                if failure is not None and not inflight:
                    state["status"] = "failed"
                    state["failed_node"] = failure
                    state["failed_nodes"] = failed_nodes
                    state.pop("pending_checkpoint", None)
                    break
                if not pending and not inflight:
                    break
                time.sleep(POLL_SECONDS)

            if failure is None and not pending and state.get("status") != "completed":
                state["status"] = "completed"
                for key in ("pending_checkpoint", "failed_node", "failed_nodes", "error"):
                    state.pop(key, None)
        except KeyboardInterrupt:
            state["status"] = "interrupted"
            state.pop("failed_node", None)
            state.pop("failed_nodes", None)
        finally:
            # Cleanup must not be abortable by a second signal; ignore further
            # interrupts until children are reaped and state is persisted.
            for _signame in ("SIGTERM", "SIGHUP"):
                _signum = getattr(signal, _signame, None)
                if _signum is not None:
                    signal.signal(_signum, signal.SIG_IGN)
            # Reap children and persist state on every exit path, including
            # errors and interrupts, so resume never loses or re-runs blindly.
            for proc, _started, _out, _err, _cmd in inflight.values():
                if proc.poll() is None:
                    _terminate_group(proc)
            deadline = time.monotonic() + ESCALATE_AFTER_SECONDS
            for proc, _started, _out, _err, _cmd in inflight.values():
                try:
                    proc.wait(timeout=max(0.0, deadline - time.monotonic()))
                except subprocess.TimeoutExpired:
                    _kill_group(proc)
            for proc, _started, _out, _err, _cmd in inflight.values():
                proc.wait()
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

        report = {"state_file": str(state_path), **state}
        rendered = json.dumps(report, indent=2)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
        print(rendered)
        if state["status"] == "completed":
            return 0
        return 1
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())