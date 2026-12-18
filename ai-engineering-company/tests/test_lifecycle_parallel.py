"""Tests for dependency-driven parallel phases: runnable fan-out, locking, transitive rework."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = TESTS_DIR.parent
LIFECYCLE_PATH = SKILL_ROOT / "scripts" / "lifecycle.py"


def complete_phase(lc, name):
    lc.phase_start(name)
    for artifact in lc.phases_by_name[name]["artifacts"]:
        lc.record(name, artifact, summary=f"completed {artifact}")
    return lc.verify(name)


@pytest.fixture
def parallel_lc(lifecycle_module, tmp_path, registry):
    lc = lifecycle_module.Lifecycle(tmp_path, registry)
    lc.init("parallel smoke", capabilities=["ui", "security"])
    return lc


def to_plan_approved(lc):
    complete_phase(lc, "intake")
    complete_phase(lc, "plan")
    lc.decide_gate("plan", "approved")


def test_runnable_lists_intake_first(parallel_lc):
    assert parallel_lc.runnable()["runnable"] == ["intake"]


def test_capability_phases_start_concurrently_after_plan_gate(parallel_lc, lifecycle_module):
    to_plan_approved(parallel_lc)
    assert parallel_lc.runnable()["runnable"] == ["ui-design", "security-assurance"]
    parallel_lc.phase_start("ui-design")
    parallel_lc.phase_start("security-assurance")  # allowed while ui-design runs
    with pytest.raises(lifecycle_module.LifecycleError, match="blocked"):
        parallel_lc.phase_start("build")


def test_phase_start_reports_concurrent_siblings(parallel_lc):
    to_plan_approved(parallel_lc)
    result = parallel_lc.phase_start("ui-design")
    assert "security-assurance" in result["concurrent_with"]


def test_build_waits_for_every_capability_phase(parallel_lc, lifecycle_module):
    to_plan_approved(parallel_lc)
    parallel_lc.phase_start("ui-design")
    parallel_lc.phase_start("security-assurance")
    complete_phase(parallel_lc, "ui-design")
    with pytest.raises(lifecycle_module.LifecycleError, match="prerequisite 'security-assurance'"):
        parallel_lc.phase_start("build")
    complete_phase(parallel_lc, "security-assurance")
    assert parallel_lc.runnable()["runnable"] == ["build"]


def test_resume_returns_all_startable_phases(parallel_lc):
    to_plan_approved(parallel_lc)
    resumed = parallel_lc.resume()
    assert resumed["action"] == "start"
    assert resumed["phases"] == ["ui-design", "security-assurance"]


def test_sequential_registry_keeps_strict_order(lifecycle_module, tmp_path, registry):
    strict = copy.deepcopy(registry)
    for phase in strict["phases"]:
        phase.pop("depends_on", None)
    lc = lifecycle_module.Lifecycle(tmp_path, strict)
    lc.init("strict", capabilities=["ui", "security"])
    to_plan_approved(lc)
    lc.phase_start("ui-design")
    with pytest.raises(lifecycle_module.LifecycleError, match="prerequisite 'ui-design'"):
        lc.phase_start("security-assurance")


def test_rework_resets_transitive_dependents_only(parallel_lc):
    to_plan_approved(parallel_lc)
    complete_phase(parallel_lc, "ui-design")
    complete_phase(parallel_lc, "security-assurance")
    complete_phase(parallel_lc, "build")
    result = parallel_lc.rework("ui-design", "design review found gaps")
    assert "ui-design" in result["reset_phases"]
    assert "build" in result["reset_phases"]
    assert "security-assurance" not in result["reset_phases"]
    assert parallel_lc.state["phases"]["security-assurance"]["status"] == "completed"


def test_concurrent_record_calls_are_serialized_by_lock(tmp_path, registry, lifecycle_module):
    lc = lifecycle_module.Lifecycle(tmp_path, registry)
    lc.init("lock smoke", capabilities=["ui", "security"])
    to_plan_approved(lc)
    lc.phase_start("ui-design")
    lc.phase_start("security-assurance")

    def record(phase, artifact):
        return subprocess.run(
            [sys.executable, str(LIFECYCLE_PATH), "record", phase, artifact,
             "--summary", f"{artifact} done", "--repo", str(tmp_path)],
            capture_output=True, text=True, check=False,
        )

    procs = [
        subprocess.Popen(
            [sys.executable, str(LIFECYCLE_PATH), "record", phase, artifact,
             "--summary", f"{artifact} done", "--repo", str(tmp_path)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        for phase, artifact in (("ui-design", "design-spec.md"),
                                ("security-assurance", "threat-model.md"))
    ]
    outcomes = [proc.communicate() for proc in procs]
    codes = [proc.returncode for proc in procs]
    assert codes == [0, 0], outcomes
    evidence = [json.loads(line) for line in
                (tmp_path / ".ai-company" / "evidence.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()]
    recorded = {entry["artifact"] for entry in evidence}
    assert {"design-spec.md", "threat-model.md"} <= recorded
    assert json.loads((tmp_path / ".ai-company" / "state.json").read_text(encoding="utf-8"))


def test_registry_rejects_forward_dep(lifecycle_module, registry, tmp_path):
    broken = copy.deepcopy(registry)
    for phase in broken["phases"]:
        if phase["name"] == "intake":
            phase["depends_on"] = ["plan"]
    path = tmp_path / "registry.json"
    path.write_text(json.dumps(broken), encoding="utf-8")
    with pytest.raises(lifecycle_module.LifecycleError, match="earlier phases"):
        lifecycle_module.load_registry(path)


def test_init_rejects_dep_on_unselected_phase(lifecycle_module, tmp_path, registry):
    broken = copy.deepcopy(registry)
    for phase in broken["phases"]:
        if phase["name"] == "ui-design":
            phase["depends_on"] = ["plan", "security-assurance"]
    lc = lifecycle_module.Lifecycle(tmp_path, broken)
    with pytest.raises(lifecycle_module.LifecycleError, match="not selected"):
        lc.init("x", capabilities=["ui"])


def test_phase_start_hint_failure_leaves_phase_pending(lifecycle_module, tmp_path, registry):
    lc = lifecycle_module.Lifecycle(tmp_path, registry)
    lc.init("hint smoke", capabilities=["ui", "security"])
    to_plan_approved(lc)
    # Corrupt the registry after init: an active sibling now declares a dep that
    # does not exist, so the advisory hint computation must fail *before* the
    # started phase is mutated.
    for phase in lc.registry["phases"]:
        if phase["name"] == "security-assurance":
            phase["depends_on"] = ["nonexistent-phase"]
    with pytest.raises(lifecycle_module.LifecycleError, match="nonexistent-phase"):
        lc.phase_start("ui-design")
    assert lc.state["phases"]["ui-design"]["status"] == "pending"


def test_lockfile_fallback_serializes(lifecycle_module, tmp_path, registry, monkeypatch):
    import threading
    import time as _time
    monkeypatch.setattr(lifecycle_module, "fcntl", None)
    lc_a = lifecycle_module.Lifecycle(tmp_path, registry)
    lc_b = lifecycle_module.Lifecycle(tmp_path, registry)
    lc_a.init("lock fallback")
    events = []

    def hold(instance, hold_seconds):
        with instance.locked():
            events.append(("enter", _time.monotonic(), instance is lc_a))
            _time.sleep(hold_seconds)
            events.append(("exit", _time.monotonic(), instance is lc_a))

    thread_a = threading.Thread(target=hold, args=(lc_a, 0.3))
    thread_a.start()
    _time.sleep(0.1)
    thread_b = threading.Thread(target=hold, args=(lc_b, 0.0))
    thread_b.start()
    thread_a.join()
    thread_b.join()
    a_enter = next(e for e in events if e[2] and e[0] == "enter")
    a_exit = next(e for e in events if e[2] and e[0] == "exit")
    b_enter = next(e for e in events if not e[2] and e[0] == "enter")
    assert b_enter[1] >= a_exit[1]


def test_lockfile_owner_does_not_steal_after_stale_takeover(
    lifecycle_module, tmp_path, registry, monkeypatch
):
    import os
    import threading
    import time as _time
    monkeypatch.setattr(lifecycle_module, "fcntl", None)
    lc_a = lifecycle_module.Lifecycle(tmp_path, registry)
    lc_b = lifecycle_module.Lifecycle(tmp_path, registry)
    lc_a.init("steal smoke")
    lock_path = tmp_path / ".ai-company" / "state.lock"
    result = {}

    def hold_a():
        with lc_a.locked():
            result["a_identity"] = lock_path.read_text(encoding="utf-8").strip()
            _time.sleep(0.3)

    thread_a = threading.Thread(target=hold_a)
    thread_a.start()
    _time.sleep(0.1)
    old = _time.time() - 300
    os.utime(lock_path, (old, old))
    # B takes the stale lock while A still holds it; A's release must not remove
    # B's lockfile.
    with lc_b.locked():
        result["b_identity"] = lock_path.read_text(encoding="utf-8").strip()
        thread_a.join()
        assert lock_path.is_file()
        assert lock_path.read_text(encoding="utf-8").strip() == result["b_identity"]
    thread_a.join()
    assert result["a_identity"] != result["b_identity"]
    assert not lock_path.exists()


def test_state_lock_file_is_created(tmp_path):
    result = subprocess.run(
        [sys.executable, str(LIFECYCLE_PATH), "init", "lock file", "--repo", str(tmp_path)],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert (tmp_path / ".ai-company" / "state.lock").is_file()