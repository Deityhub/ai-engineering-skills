#!/usr/bin/env python3
"""Run command-backed DAG steps in dependency order, pausing at approval gates.

Used for parallel multi-agent decomposition within a lifecycle phase. Phase-level
state, evidence, and gates are owned by lifecycle.py; this runner executes an
individual DAG with resume support and checkpoint pausing.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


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


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Execute command-backed DAG steps; checkpoint nodes require explicit approval."
    )
    parser.add_argument("--dag", required=True, type=Path, help="DAG JSON file")
    parser.add_argument("--agents-dir", type=Path, help="Directory of <agent_type>.json command definitions")
    parser.add_argument("--state", type=Path, help="Resume state file (defaults to <dag>.state.json)")
    parser.add_argument("--approve-checkpoint", action="append", default=[], metavar="NODE",
                        help="Approve a checkpoint node; may be repeated")
    parser.add_argument("--output", type=Path, help="Write the final execution report to this file")
    args = parser.parse_args()

    try:
        dag = load_json(args.dag)
        nodes, dependencies = validate_dag(dag)
        dag_hash = hashlib.sha256(json.dumps(dag, sort_keys=True).encode("utf-8")).hexdigest()
        state_path = args.state or args.dag.with_suffix(args.dag.suffix + ".state.json")
        if state_path.exists():
            state = load_json(state_path)
            if not isinstance(state, dict) or not isinstance(state.get("completed"), dict):
                raise ValueError(f"State file {state_path} has an invalid format")
            if state.get("dag_sha256") != dag_hash:
                raise ValueError(f"State file {state_path} belongs to a different DAG")
        else:
            state = {"dag_sha256": dag_hash, "completed": {}, "status": "running"}

        by_id = {node["id"]: node for node in nodes}
        unknown_approvals = sorted(set(args.approve_checkpoint) - set(by_id))
        if unknown_approvals:
            raise ValueError(f"Approvals refer to unknown nodes: {', '.join(unknown_approvals)}")
        approved = set(args.approve_checkpoint)
        pending = set(by_id) - set(state["completed"])

        while pending:
            ready = sorted(node_id for node_id in pending
                           if set(dependencies[node_id]) <= set(state["completed"]))
            if not ready:
                break
            node_id = ready[0]
            node = by_id[node_id]
            if node.get("checkpoint") and node_id not in approved:
                state.update(status="awaiting_approval", pending_checkpoint=node_id)
                break
            command = command_for(node, args.agents_dir)
            env = os.environ.copy()
            env["AGENT_INPUT_JSON"] = json.dumps(
                {dep: state["completed"][dep]["output"] for dep in dependencies[node_id]},
                sort_keys=True,
            )
            cwd = node.get("cwd")
            result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=False)
            state["completed"][node_id] = {
                "command": command,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "output": _parse_output(result.stdout),
            }
            if result.returncode != 0:
                state.update(status="failed", failed_node=node_id)
                break
            pending.remove(node_id)
            state.pop("pending_checkpoint", None)
            state["status"] = "running"

        if state.get("status") == "running" and not pending:
            state["status"] = "completed"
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


def _parse_output(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


if __name__ == "__main__":
    raise SystemExit(main())
