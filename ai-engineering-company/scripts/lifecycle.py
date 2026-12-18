#!/usr/bin/env python3
"""Lifecycle state machine for the AI Engineering Company delivery loop.

This script is the state authority, evidence ledger, and gate enforcer. It never
performs the engineering work and never fabricates results: the AI client (or a
human) executes each phase, then records what actually happened with real exit
codes and artifacts. Phases cannot complete, and later phases cannot start,
without recorded successful evidence and approved human gates.

Phases may run concurrently: a phase declares optional `depends_on` prerequisites
in the registry (default: every earlier phase, i.e. strict sequential order).
Phases whose dependencies are resolved may be started at the same time, so
independent work can be handed to separate agents. All mutations take an
exclusive lock on .ai-company/state.lock and state.json is written atomically,
so concurrent agents cannot corrupt the run. `runnable` lists every phase that
can start right now.

State lives in <repo>/.ai-company/ (state.json + evidence.jsonl). The phase
order, owning skills, required artifacts, dependencies, and gates come from
assets/registry.json.

Exit codes: 0 success, 1 verification failure, 2 state/usage error.
"""

import argparse
import hashlib
import json
import os
import sys
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Set, Tuple

try:
    import fcntl
except ImportError:  # non-POSIX fallback: atomic saves only, no advisory lock
    fcntl = None

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_REGISTRY = SCRIPT_DIR.parent / "assets" / "registry.json"
STATE_DIRNAME = ".ai-company"
LOCK_ACQUIRE_TIMEOUT_SECONDS = 30.0
LOCK_STALE_SECONDS = 120.0


class LifecycleError(Exception):
    """State or usage error (exit code 2)."""


class VerifyError(Exception):
    """Verification failure (exit code 1); carries a machine-readable payload."""

    def __init__(self, message: str, errors: List[str]):
        super().__init__(message)
        self.errors = errors


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_registry(path: Path) -> Dict[str, Any]:
    try:
        registry = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LifecycleError(f"Cannot read registry {path}: {exc}") from exc
    for key in ("gates", "capabilities", "phases"):
        if not isinstance(registry.get(key), (list, dict)) or not registry[key]:
            raise LifecycleError(f"Registry missing or empty '{key}' section")
    names = [phase["name"] for phase in registry["phases"]]
    if len(names) != len(set(names)):
        raise LifecycleError("Registry contains duplicate phase names")
    gate_phases = {gate["after_phase"] for gate in registry["gates"]}
    unknown = gate_phases - set(names)
    if unknown:
        raise LifecycleError(f"Registry gates reference unknown phases: {sorted(unknown)}")
    final_phase = max(registry["phases"], key=lambda p: p["order"])["name"]
    if not any(gate["after_phase"] == final_phase for gate in registry["gates"]):
        raise LifecycleError(f"Registry must define a gate after the final phase '{final_phase}'")
    order_by_name = {phase["name"]: phase["order"] for phase in registry["phases"]}
    for phase in registry["phases"]:
        capability = phase.get("capability")
        if capability and capability not in registry["capabilities"]:
            raise LifecycleError(f"Phase '{phase['name']}' references unknown capability '{capability}'")
        deps = phase.get("depends_on", [])
        if not isinstance(deps, list) or not all(isinstance(dep, str) for dep in deps):
            raise LifecycleError(f"Phase '{phase['name']}' depends_on must be a list of phase names")
        unknown_deps = set(deps) - set(names)
        if unknown_deps:
            raise LifecycleError(f"Phase '{phase['name']}' depends on unknown phases: {sorted(unknown_deps)}")
        if phase["name"] in deps:
            raise LifecycleError(f"Phase '{phase['name']}' cannot depend on itself")
        # A dependency on a later-ordered phase would close a cycle with the
        # implicit "every earlier phase" edge that effective_deps applies to the
        # target, deadlocking the run at runtime.
        forward = [dep for dep in deps if order_by_name[dep] >= order_by_name[phase["name"]]]
        if forward:
            raise LifecycleError(
                f"Phase '{phase['name']}' depends_on must reference earlier phases, got: {sorted(forward)}"
            )
    return registry


class Lifecycle:
    def __init__(self, repo: Path, registry: Dict[str, Any]):
        self.repo = Path(repo).resolve()
        self.registry = registry
        self.dir = self.repo / STATE_DIRNAME
        self.state_path = self.dir / "state.json"
        self.evidence_path = self.dir / "evidence.jsonl"
        self._state: Optional[Dict[str, Any]] = None
        self.phases_by_name = {phase["name"]: phase for phase in registry["phases"]}
        self.gates_by_name = {gate["name"]: gate for gate in registry["gates"]}

    # -- persistence ---------------------------------------------------------

    @property
    def state(self) -> Dict[str, Any]:
        if self._state is None:
            self.load()
        assert self._state is not None
        return self._state

    def load(self) -> Dict[str, Any]:
        if not self.state_path.is_file():
            raise LifecycleError(f"No active run in {self.repo}; start with 'init'")
        try:
            self._state = json.loads(self.state_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise LifecycleError(f"Corrupt state file {self.state_path}: {exc}") from exc
        return self._state

    def save(self) -> None:
        assert self._state is not None
        self._state["updated_at"] = utc_now()
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp_path = self.dir / f"state.json.{os.getpid()}.tmp"
        tmp_path.write_text(json.dumps(self._state, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp_path, self.state_path)

    @contextmanager
    def locked(self) -> Iterator[None]:
        """Exclusive advisory lock serializing every state mutation across agents.

        Uses flock where available; on platforms without fcntl it falls back to
        an O_CREAT|O_EXCL lockfile with mtime-based staleness detection, so the
        serialization guarantee holds on every supported platform.
        """
        self.dir.mkdir(parents=True, exist_ok=True)
        if fcntl is not None:
            handle = (self.dir / "state.lock").open("a+")
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
                handle.close()
            return
        lock_path = self.dir / "state.lock"
        deadline = time.monotonic() + LOCK_ACQUIRE_TIMEOUT_SECONDS
        while True:
            try:
                fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise LifecycleError(
                        f"Could not acquire {lock_path} within "
                        f"{LOCK_ACQUIRE_TIMEOUT_SECONDS:.0f}s; another agent holds the run lock"
                    )
                try:
                    if time.time() - lock_path.stat().st_mtime > LOCK_STALE_SECONDS:
                        # Rename first so the unlink can only ever remove the
                        # exact inode we judged stale, never a fresh lockfile a
                        # third process created in the meantime.
                        stale_path = lock_path.with_name(
                            f"{lock_path.name}.stale.{os.getpid()}.{uuid.uuid4().hex}"
                        )
                        os.rename(lock_path, stale_path)
                        stale_path.unlink()
                        continue
                except OSError:
                    continue
                time.sleep(0.05)
                continue
            break
        identity = f"{os.getpid()}:{uuid.uuid4().hex}"
        try:
            os.write(fd, identity.encode("utf-8"))
            yield
        finally:
            os.close(fd)
            try:
                # Only remove our own lockfile; after a stale takeover the file
                # may already belong to the new owner.
                if lock_path.read_text(encoding="utf-8").strip() == identity:
                    lock_path.unlink()
            except OSError:
                pass

    def evidence(self) -> List[Dict[str, Any]]:
        if not self.evidence_path.is_file():
            return []
        entries = []
        for line in self.evidence_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                entries.append(json.loads(line))
        return entries

    # -- registry helpers ----------------------------------------------------

    def _select_phases(self, capabilities: set) -> List[Dict[str, Any]]:
        return [
            phase for phase in sorted(self.registry["phases"], key=lambda p: p["order"])
            if phase.get("required") or phase.get("capability") in capabilities
        ]

    def active_phases(self) -> List[Dict[str, Any]]:
        phases = self._select_phases(set(self.state.get("capabilities", [])))
        unknown = set(self.state.get("phases", {})) - {p["name"] for p in phases}
        if unknown:
            raise LifecycleError(f"State references unknown phases: {sorted(unknown)}")
        return phases

    def phase_index(self, name: str) -> int:
        order = [phase["name"] for phase in self.active_phases()]
        if name not in order:
            raise LifecycleError(
                f"Unknown or unselected phase '{name}'. Active phases: {', '.join(order)}"
            )
        return order.index(name)

    def instruction_pack(self, name: str) -> Dict[str, Any]:
        phase = self.phases_by_name[name]
        return {
            "phase": name,
            "skill": phase["skill"],
            "description": phase["description"],
            "guidance": phase.get("guidance", []),
            "required_artifacts": phase["artifacts"],
            "gate": phase.get("gate"),
        }

    # -- dependency helpers ---------------------------------------------------

    def effective_deps(self, name: str) -> List[str]:
        """Declared depends_on when present, else every earlier active phase."""
        order = [phase["name"] for phase in self.active_phases()]
        if name not in order:
            raise LifecycleError(f"Unknown or unselected phase '{name}'")
        declared = self.phases_by_name[name].get("depends_on")
        if declared is not None:
            inactive = [dep for dep in declared if dep not in order]
            if inactive:
                raise LifecycleError(
                    f"Phase '{name}' depends on phases not active in this run: {inactive}"
                )
            return list(declared)
        return order[:order.index(name)]

    def ancestors(self, name: str) -> Set[str]:
        seen: Set[str] = set()
        stack = [name]
        while stack:
            for dep in self.effective_deps(stack.pop()):
                if dep not in seen:
                    seen.add(dep)
                    stack.append(dep)
        return seen

    def dependents(self, name: str) -> Set[str]:
        reverse: Dict[str, List[str]] = {}
        for phase in self.active_phases():
            for dep in self.effective_deps(phase["name"]):
                reverse.setdefault(dep, []).append(phase["name"])
        seen: Set[str] = set()
        stack = [name]
        while stack:
            for child in reverse.get(stack.pop(), []):
                if child not in seen:
                    seen.add(child)
                    stack.append(child)
        return seen

    def gates_for(self, names: Set[str]) -> List[str]:
        return [gate["name"] for gate in self.registry["gates"] if gate["after_phase"] in names]

    def startable(self, name: str) -> Tuple[bool, List[str]]:
        """True when all effective deps are resolved and ancestor gates approved."""
        reasons: List[str] = []
        for dep in self.effective_deps(name):
            status = self.state["phases"][dep]["status"]
            if status not in ("completed", "na"):
                reasons.append(f"prerequisite '{dep}' is '{status}'")
        for gate_name in self.gates_for(self.ancestors(name)):
            gate = self.state["gates"][gate_name]
            if gate["status"] != "approved":
                reasons.append(
                    f"human gate '{gate_name}' is '{gate['status']}' "
                    f"(required before proceeding past '{self.gates_by_name[gate_name]['after_phase']}')"
                )
        return (not reasons), reasons

    def runnable(self) -> Dict[str, Any]:
        result: Dict[str, Any] = {"runnable": [], "blocked": {}}
        for phase in self.active_phases():
            name = phase["name"]
            if self.state["phases"][name]["status"] != "pending":
                continue
            ok, reasons = self.startable(name)
            if ok:
                result["runnable"].append(name)
            else:
                result["blocked"][name] = reasons
        return result

    # -- commands ------------------------------------------------------------

    def init(self, request: str, capabilities: Optional[List[str]] = None, force: bool = False) -> Dict[str, Any]:
        if self.state_path.exists() and not force:
            raise LifecycleError(f"Run already exists in {self.dir}; pass --force to reinitialize")
        capabilities = capabilities or []
        unknown = set(capabilities) - set(self.registry["capabilities"])
        if unknown:
            raise LifecycleError(f"Unknown capabilities: {sorted(unknown)}. Known: {sorted(self.registry['capabilities'])}")
        selected = self._select_phases(set(capabilities))
        selected_names = {phase["name"] for phase in selected}
        for phase in selected:
            inactive = [dep for dep in phase.get("depends_on", []) if dep not in selected_names]
            if inactive:
                raise LifecycleError(
                    f"Phase '{phase['name']}' depends on phases not selected for this run: {inactive}"
                )
        self._state = {
            "run_id": uuid.uuid4().hex[:12],
            "request": request,
            "repo": str(self.repo),
            "capabilities": capabilities,
            "created_at": utc_now(),
            "updated_at": utc_now(),
            "status": "active",
            "phases": {
                phase["name"]: {"status": "pending", "na_reason": None, "epoch": 0}
                for phase in selected
            },
            "gates": {
                gate["name"]: {"status": "pending", "decided_at": None, "reason": None}
                for gate in self.registry["gates"]
            },
        }
        self.save()
        first = self.active_phases()[0]
        return {"state": self._state, "next": self.instruction_pack(first["name"])}

    def phase_start(self, name: str) -> Dict[str, Any]:
        phases = self.active_phases()
        self.phase_index(name)
        phase_state = self.state["phases"][name]
        if phase_state["status"] == "completed":
            raise LifecycleError(f"Phase '{name}' is already completed")
        if phase_state["status"] == "na":
            raise LifecycleError(f"Phase '{name}' is marked not applicable")
        ok, reasons = self.startable(name)
        if not ok:
            raise LifecycleError(f"Phase '{name}' blocked: {'; '.join(reasons)}")
        # Compute the advisory siblings before mutating state, so an invalid
        # registry hint can never leave a phase started after a failed command.
        concurrent = [
            other["name"] for other in phases
            if other["name"] != name
            and self.state["phases"][other["name"]]["status"] == "pending"
            and self.startable(other["name"])[0]
        ]
        phase_state["status"] = "running"
        self.save()
        result = self.instruction_pack(name)
        if concurrent:
            result["concurrent_with"] = concurrent
            result["note"] = (
                "These phases have no dependency on each other; run them concurrently in "
                "separate agents and record each one's evidence independently."
            )
        return result

    def record(
        self,
        phase_name: str,
        artifact: str,
        file: Optional[Path] = None,
        exit_code: int = 0,
        summary: Optional[str] = None,
        log: Optional[Path] = None,
    ) -> Dict[str, Any]:
        phases = {p["name"]: p for p in self.active_phases()}
        if phase_name not in phases:
            raise LifecycleError(f"Unknown or unselected phase '{phase_name}'")
        phase_state = self.state["phases"][phase_name]
        if phase_state["status"] not in ("running", "failed"):
            raise LifecycleError(
                f"Cannot record to phase '{phase_name}' with status '{phase_state['status']}' "
                "(start it first)"
            )
        phase = phases[phase_name]
        if artifact not in phase["artifacts"]:
            raise LifecycleError(
                f"Artifact '{artifact}' is not declared for phase '{phase_name}'. "
                f"Declared: {', '.join(phase['artifacts'])}"
            )
        file_path = None
        sha256 = None
        if file is not None:
            file_path = Path(file)
            if not file_path.is_file():
                raise LifecycleError(f"Artifact file does not exist: {file_path}")
            sha256 = hashlib.sha256(file_path.read_bytes()).hexdigest()
        if file_path is None and not (summary and summary.strip()):
            raise LifecycleError(f"Recording '{artifact}' requires --summary when no --file is given")
        entry = {
            "recorded_at": utc_now(),
            "run_id": self.state["run_id"],
            "epoch": phase_state.get("epoch", 0),
            "phase": phase_name,
            "artifact": artifact,
            "exit_code": exit_code,
            "summary": summary.strip() if summary else None,
            "file": str(file_path) if file_path else None,
            "sha256": sha256,
            "log": str(log) if log else None,
        }
        self.evidence_path.parent.mkdir(parents=True, exist_ok=True)
        with self.evidence_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
        if exit_code != 0:
            phase_state["status"] = "failed"
            self.save()
        return entry

    def _completed_artifacts(self, phase_name: str) -> set:
        """Artifacts with successful evidence for the current run and phase epoch.

        Evidence from earlier runs (init --force) or earlier epochs (rework) is
        preserved in the ledger but never satisfies verification.
        """
        run_id = self.state["run_id"]
        epoch = self.state["phases"][phase_name].get("epoch", 0)
        return {
            entry["artifact"] for entry in self.evidence()
            if entry["phase"] == phase_name and entry["exit_code"] == 0
            and entry.get("run_id") == run_id and entry.get("epoch", 0) == epoch
        }

    def verify(self, phase_name: str) -> Dict[str, Any]:
        phases = {p["name"]: p for p in self.active_phases()}
        if phase_name not in phases:
            raise LifecycleError(f"Unknown or unselected phase '{phase_name}'")
        phase_state = self.state["phases"][phase_name]
        if phase_state["status"] != "running":
            raise LifecycleError(f"Cannot verify phase '{phase_name}' with status '{phase_state['status']}'")
        recorded = self._completed_artifacts(phase_name)
        missing = [
            artifact for artifact in phases[phase_name]["artifacts"]
            if artifact not in recorded
        ]
        if missing:
            phase_state["status"] = "failed"
            self.save()
            raise VerifyError(
                f"Phase '{phase_name}' verification failed",
                [f"missing successful evidence for artifact '{artifact}'" for artifact in missing],
            )
        phase_state["status"] = "completed"
        self.save()
        return {"phase": phase_name, "status": "completed", "gate": phases[phase_name].get("gate")}

    def decide_gate(self, gate_name: str, decision: str, reason: Optional[str] = None) -> Dict[str, Any]:
        if gate_name not in self.gates_by_name:
            raise LifecycleError(f"Unknown gate '{gate_name}'. Gates: {', '.join(self.gates_by_name)}")
        gate = self.state["gates"][gate_name]
        if gate["status"] != "pending":
            raise LifecycleError(f"Gate '{gate_name}' is already '{gate['status']}'")
        after_phase = self.gates_by_name[gate_name]["after_phase"]
        phase_state = self.state["phases"].get(after_phase)
        if phase_state is None:
            raise LifecycleError(f"Gate '{gate_name}' phase '{after_phase}' is not part of this run")
        if phase_state["status"] not in ("completed", "na"):
            raise LifecycleError(
                f"Gate '{gate_name}' can only be decided after phase '{after_phase}' completes "
                f"(current status: '{phase_state['status']}')"
            )
        gate["status"] = decision
        gate["decided_at"] = utc_now()
        gate["reason"] = reason
        self.save()
        return gate

    def rework(self, phase_name: str, reason: str) -> Dict[str, Any]:
        phases = self.active_phases()
        names = [phase["name"] for phase in phases]
        if phase_name not in names:
            raise LifecycleError(f"Unknown or unselected phase '{phase_name}'")
        if not (reason and reason.strip()):
            raise LifecycleError("Rework requires a reason (what triggered it, e.g. review findings)")
        dependents = self.dependents(phase_name)
        reset_names = [name for name in names if name == phase_name or name in dependents]
        statuses = {name: self.state["phases"][name]["status"] for name in reset_names}
        if all(status == "pending" for status in statuses.values()):
            raise LifecycleError(f"Nothing to rework: phases from '{phase_name}' are already pending")
        for name in reset_names:
            self.state["phases"][name]["status"] = "pending"
            self.state["phases"][name]["na_reason"] = None
            self.state["phases"][name]["epoch"] = self.state["phases"][name].get("epoch", 0) + 1
        reset_gates = []
        for gate in self.registry["gates"]:
            if gate["after_phase"] in reset_names:
                gate_state = self.state["gates"][gate["name"]]
                if gate_state["status"] != "pending":
                    gate_state["status"] = "pending"
                    gate_state["decided_at"] = None
                    gate_state["reason"] = None
                    reset_gates.append(gate["name"])
        self.state.setdefault("reworks", []).append({
            "phase": phase_name,
            "reason": reason.strip(),
            "at": utc_now(),
            "reset_phases": reset_names,
            "reset_gates": reset_gates,
        })
        self.save()
        return {
            "reworked_from": phase_name,
            "reason": reason.strip(),
            "reset_phases": reset_names,
            "reset_gates": reset_gates,
            "note": "Evidence ledger preserved, but reset phases advanced their evidence epoch: "
                    "pre-rework evidence no longer satisfies verify. Re-run the phases and "
                    "re-decide their gates.",
        }

    def mark_na(self, phase_name: str, reason: str) -> Dict[str, Any]:
        phase = self.phases_by_name.get(phase_name)
        if phase is None or phase_name not in self.state["phases"]:
            raise LifecycleError(f"Unknown or unselected phase '{phase_name}'")
        if phase.get("required"):
            raise LifecycleError(f"Phase '{phase_name}' is required and cannot be skipped")
        phase_state = self.state["phases"][phase_name]
        if phase_state["status"] != "pending":
            raise LifecycleError(f"Cannot mark phase '{phase_name}' ({phase_state['status']}) as not applicable")
        if not (reason and reason.strip()):
            raise LifecycleError("Marking a phase not applicable requires a reason")
        phase_state["status"] = "na"
        phase_state["na_reason"] = reason.strip()
        self.save()
        return phase_state

    def _closing_gate(self) -> str:
        final_phase = max(self.registry["phases"], key=lambda p: p["order"])["name"]
        for gate in self.registry["gates"]:
            if gate["after_phase"] == final_phase:
                return gate["name"]
        raise LifecycleError(f"Registry defines no gate after the final phase '{final_phase}'")

    def close(self) -> Dict[str, Any]:
        unresolved = [
            name for name, phase in self.state["phases"].items()
            if phase["status"] not in ("completed", "na")
        ]
        if unresolved:
            raise LifecycleError(f"Cannot close: phases not completed or marked N/A: {sorted(unresolved)}")
        closing_gate_name = self._closing_gate()
        close_gate = self.state["gates"].get(closing_gate_name)
        if close_gate is None or close_gate["status"] != "approved":
            raise LifecycleError(f"Cannot close: human gate '{closing_gate_name}' is not approved")
        self.state["status"] = "done"
        self.save()
        return {
            "run_id": self.state["run_id"],
            "request": self.state["request"],
            "status": "done",
            "phases": {name: phase["status"] for name, phase in self.state["phases"].items()},
            "gates": {name: gate["status"] for name, gate in self.state["gates"].items()},
            "evidence_entries": len(self.evidence()),
        }

    def status(self) -> Dict[str, Any]:
        return {
            "run_id": self.state["run_id"],
            "request": self.state["request"],
            "repo": self.state.get("repo"),
            "status": self.state["status"],
            "capabilities": self.state.get("capabilities", []),
            "phases": {name: phase["status"] for name, phase in self.state["phases"].items()},
            "gates": {name: gate["status"] for name, gate in self.state["gates"].items()},
            "evidence_entries": len(self.evidence()),
        }

    def resume(self) -> Dict[str, Any]:
        if self.state["status"] == "done":
            return {"action": "done", "message": "Run is closed."}
        phases = self.active_phases()
        for phase in phases:
            if self.state["phases"][phase["name"]]["status"] == "failed":
                return {"action": "retry", "phase": phase["name"],
                        "message": f"Phase '{phase['name']}' failed; fix the issue and run 'phase start {phase['name']}'."}
        for phase in phases:
            if self.state["phases"][phase["name"]]["status"] == "running":
                recorded = self._completed_artifacts(phase["name"])
                missing = [a for a in phase["artifacts"] if a not in recorded]
                return {"action": "continue", "phase": phase["name"], "missing_artifacts": missing,
                        "message": f"Phase '{phase['name']}' is running; record {', '.join(missing) or 'nothing'}."}
        runnable: List[str] = []
        for phase in phases:
            name = phase["name"]
            if self.state["phases"][name]["status"] == "pending" and self.startable(name)[0]:
                runnable.append(name)
        if not runnable:
            for phase in phases:
                name = phase["name"]
                if self.state["phases"][name]["status"] != "pending":
                    continue
                for gate_name in self.gates_for(self.ancestors(name)):
                    gate_state = self.state["gates"][gate_name]
                    gated_phase = self.gates_by_name[gate_name]["after_phase"]
                    if gate_state["status"] == "rejected":
                        return {"action": "rework", "gate": gate_name, "phase": gated_phase,
                                "message": f"Gate '{gate_name}' was rejected. Re-run from '{gated_phase}' "
                                           f"(or an earlier phase if code must change): "
                                           f"lifecycle.py rework <phase> --reason \"gate '{gate_name}' rejected\"."}
                    if gate_state["status"] != "approved":
                        return {"action": "await-approval", "gate": gate_name, "phase": name,
                                "message": f"HUMAN APPROVAL REQUIRED: gate '{gate_name}' before starting '{name}'."}
        if runnable:
            return {"action": "start", "phases": runnable, "phase": runnable[0],
                    "message": f"Start phase(s) {', '.join(runnable)}; phases without shared "
                               f"dependencies may run concurrently in separate agents."}
        return {"action": "done", "message": "All phases resolved; run 'close' after gate approval."}


# -- CLI ----------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    # Shared options accepted both before and after the subcommand. SUPPRESS
    # defaults prevent subparser values from clobbering main-parser values.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--repo", type=Path, default=argparse.SUPPRESS,
                        help="Target repository (default: cwd)")
    common.add_argument("--registry", type=Path, default=argparse.SUPPRESS,
                        help="Capability registry JSON")
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                        help="Emit JSON on stdout (including errors)")

    parser = argparse.ArgumentParser(
        description="Lifecycle state machine: phases, evidence ledger, and human gates for end-to-end delivery."
    )
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Target repository (default: cwd)")
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY, help="Capability registry JSON")
    parser.add_argument("--json", action="store_true", help="Emit JSON on stdout (including errors)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", parents=[common], help="Initialize a delivery run for a request")
    p_init.add_argument("request", nargs="+", help="The feature request or problem statement")
    p_init.add_argument("--capabilities", default="", help="Comma-separated conditional capabilities: ui,security,ai,data")
    p_init.add_argument("--force", action="store_true", help="Reinitialize if a run already exists")

    sub.add_parser("status", parents=[common], help="Show run status")
    sub.add_parser("resume", parents=[common], help="Show the next required action")
    sub.add_parser("runnable", parents=[common],
                   help="List phases that can start now (fan-out point for concurrent agents)")
    sub.add_parser("registry", parents=[common], help="Print the capability registry")

    p_phase = sub.add_parser("phase", parents=[common], help="Phase operations")
    phase_sub = p_phase.add_subparsers(required=True)
    p_start = phase_sub.add_parser("start", parents=[common],
                                   help="Start a phase (enforces prerequisites and gates)")
    p_start.add_argument("name")

    p_record = sub.add_parser("record", parents=[common], help="Record evidence for a phase artifact")
    p_record.add_argument("phase")
    p_record.add_argument("artifact")
    p_record.add_argument("--file", type=Path, help="Artifact file produced by the work")
    p_record.add_argument("--exit-code", type=int, default=0, help="Exit status of the producing command")
    p_record.add_argument("--summary", help="What was observed (required without --file)")
    p_record.add_argument("--log", type=Path, help="Raw command output to retain")

    p_verify = sub.add_parser("verify", parents=[common],
                              help="Verify a phase has successful evidence for all artifacts")
    p_verify.add_argument("phase")

    p_approve = sub.add_parser("approve", parents=[common],
                               help="Approve a human gate (after its phase completes)")
    p_approve.add_argument("gate")

    p_reject = sub.add_parser("reject", parents=[common], help="Reject a human gate")
    p_reject.add_argument("gate")
    p_reject.add_argument("--reason", help="Reason for rejection")

    p_na = sub.add_parser("na", parents=[common], help="Mark a conditional phase not applicable")
    p_na.add_argument("phase")
    p_na.add_argument("--reason", required=True, help="Why the phase does not apply")

    p_rework = sub.add_parser("rework", parents=[common],
                              help="Reset a phase and everything after it (e.g. to fix review findings)")
    p_rework.add_argument("phase")
    p_rework.add_argument("--reason", required=True, help="What triggered the rework (e.g. review findings F1,F3)")

    sub.add_parser("close", parents=[common],
                   help="Close the run (all phases resolved + close gate approved)")
    return parser


def run_command(args: argparse.Namespace, lifecycle: Lifecycle) -> Dict[str, Any]:
    command = args.command
    if command == "init":
        capabilities = [c.strip() for c in args.capabilities.split(",") if c.strip()]
        return lifecycle.init(" ".join(args.request), capabilities=capabilities, force=args.force)
    if command == "status":
        return lifecycle.status()
    if command == "resume":
        return lifecycle.resume()
    if command == "runnable":
        return lifecycle.runnable()
    if command == "registry":
        return lifecycle.registry
    if command == "phase":
        return lifecycle.phase_start(args.name)
    if command == "record":
        return lifecycle.record(
            args.phase, args.artifact, file=args.file, exit_code=args.exit_code,
            summary=args.summary, log=args.log,
        )
    if command == "verify":
        return lifecycle.verify(args.phase)
    if command == "approve":
        return lifecycle.decide_gate(args.gate, "approved")
    if command == "reject":
        return lifecycle.decide_gate(args.gate, "rejected", reason=args.reason)
    if command == "na":
        return lifecycle.mark_na(args.phase, args.reason)
    if command == "rework":
        return lifecycle.rework(args.phase, args.reason)
    if command == "close":
        return lifecycle.close()
    raise LifecycleError(f"Unknown command '{command}'")


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    as_json = args.json
    try:
        registry = load_registry(args.registry)
        lifecycle = Lifecycle(args.repo, registry)
        with lifecycle.locked():
            result = run_command(args, lifecycle)
    except VerifyError as exc:
        payload = {"ok": False, "error": str(exc), "errors": exc.errors}
        if as_json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"FAIL: {exc}", file=sys.stderr)
            for error in exc.errors:
                print(f"  - {error}", file=sys.stderr)
        return 1
    except LifecycleError as exc:
        payload = {"ok": False, "error": str(exc)}
        if as_json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        payload = {"ok": False, "error": str(exc)}
        if as_json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 2
    if as_json:
        print(json.dumps({"ok": True, **({"result": result} if args.command != "registry" else result)}, indent=2, default=str))
    else:
        print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())