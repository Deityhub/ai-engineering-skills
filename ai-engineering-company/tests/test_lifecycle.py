"""Tests for the lifecycle state machine: gates, evidence, failure propagation, resume."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = TESTS_DIR.parent
REPO_ROOT = SKILL_ROOT.parent
LIFECYCLE_PATH = SKILL_ROOT / "scripts" / "lifecycle.py"


def complete_phase(lc, name):
    lc.phase_start(name)
    for artifact in lc.phases_by_name[name]["artifacts"]:
        lc.record(name, artifact, summary=f"completed {artifact}")
    return lc.verify(name)


def run_to(lc, target):
    """Complete every phase before `target` (including required gate approvals)."""
    order = [phase["name"] for phase in lc.active_phases()]
    for name in order[: order.index(target)]:
        complete_phase(lc, name)
        gate = lc.phases_by_name[name].get("gate")
        if gate:
            lc.decide_gate(gate, "approved")


def test_init_creates_state_and_instruction_pack(lc):
    result = lc.init("Add a health-check endpoint")
    assert result["state"]["status"] == "active"
    assert result["next"]["phase"] == "intake"
    assert set(result["state"]["phases"]) == {
        "intake", "plan", "build", "verify", "review", "docs",
        "release-ready", "deploy", "post-release",
    }


def test_init_with_capabilities_includes_conditional_phases(lc):
    result = lc.init("Build AI chat with UI", capabilities=["ui", "ai"])
    phases = set(result["state"]["phases"])
    assert {"ui-design", "ai-assurance"} <= phases
    assert "security-assurance" not in phases
    assert "data-migration" not in phases


def test_init_rejects_unknown_capability(lc, lifecycle_module):
    with pytest.raises(lifecycle_module.LifecycleError, match="Unknown capabilities"):
        lc.init("x", capabilities=["blockchain"])


def test_init_twice_requires_force(lc, lifecycle_module):
    lc.init("first")
    with pytest.raises(lifecycle_module.LifecycleError, match="--force"):
        lc.init("second")
    lc.init("second", force=True)


def test_verify_blocks_without_evidence(lc, lifecycle_module):
    lc.init("x")
    lc.phase_start("intake")
    with pytest.raises(lifecycle_module.VerifyError) as excinfo:
        lc.verify("intake")
    assert any("baseline.md" in error for error in excinfo.value.errors)
    assert lc.state["phases"]["intake"]["status"] == "failed"


def test_gate_blocks_next_phase_until_approved(lc, lifecycle_module):
    lc.init("x")
    complete_phase(lc, "intake")
    complete_phase(lc, "plan")
    with pytest.raises(lifecycle_module.LifecycleError, match="gate 'plan'"):
        lc.phase_start("build")
    lc.decide_gate("plan", "approved")
    assert lc.phase_start("build")["phase"] == "build"


def test_gate_cannot_be_decided_before_phase_completes(lc, lifecycle_module):
    lc.init("x")
    with pytest.raises(lifecycle_module.LifecycleError, match="after phase 'plan' completes"):
        lc.decide_gate("plan", "approved")


def test_failure_propagation_and_retry(lc, lifecycle_module):
    lc.init("x")
    lc.phase_start("intake")
    lc.record("intake", "baseline.md", exit_code=1, summary="command failed")
    assert lc.state["phases"]["intake"]["status"] == "failed"
    with pytest.raises(lifecycle_module.LifecycleError, match="prerequisite 'intake' is 'failed'"):
        lc.phase_start("plan")
    lc.phase_start("intake")  # retry allowed on failed phase
    lc.record("intake", "baseline.md", summary="fixed and re-ran")
    lc.verify("intake")
    assert lc.state["phases"]["intake"]["status"] == "completed"


def test_record_rejects_undeclared_artifact(lc, lifecycle_module):
    lc.init("x")
    lc.phase_start("intake")
    with pytest.raises(lifecycle_module.LifecycleError, match="not declared"):
        lc.record("intake", "vibes.md", summary="nope")


def test_record_requires_summary_or_file(lc, lifecycle_module):
    lc.init("x")
    lc.phase_start("intake")
    with pytest.raises(lifecycle_module.LifecycleError, match="--summary"):
        lc.record("intake", "baseline.md")


def test_record_rejects_missing_file(lc, lifecycle_module, tmp_path):
    lc.init("x")
    lc.phase_start("intake")
    with pytest.raises(lifecycle_module.LifecycleError, match="does not exist"):
        lc.record("intake", "baseline.md", file=tmp_path / "missing.md")


def test_record_to_completed_phase_rejected(lc, lifecycle_module):
    lc.init("x")
    complete_phase(lc, "intake")
    with pytest.raises(lifecycle_module.LifecycleError, match="status 'completed'"):
        lc.record("intake", "baseline.md", summary="late")


def test_deploy_requires_health_evidence(lc, lifecycle_module):
    lc.init("x")
    run_to(lc, "deploy")
    lc.phase_start("deploy")
    with pytest.raises(lifecycle_module.VerifyError) as excinfo:
        lc.verify("deploy")
    joined = " ".join(excinfo.value.errors)
    assert "deploy-log.md" in joined
    assert "health-check.md" in joined
    # Evidence may continue to be recorded on a failed phase; retry restarts it.
    lc.record("deploy", "deploy-log.md", summary="staging deploy succeeded")
    lc.record("deploy", "health-check.md", summary="curl healthz exit 0")
    lc.phase_start("deploy")
    assert lc.verify("deploy")["status"] == "completed"


def test_na_requires_reason_and_only_for_conditional(lc, lifecycle_module):
    lc.init("x", capabilities=["ui"])
    with pytest.raises(lifecycle_module.LifecycleError, match="required"):
        lc.mark_na("plan", "not needed")
    with pytest.raises(lifecycle_module.LifecycleError, match="requires a reason"):
        lc.mark_na("ui-design", "")
    lc.mark_na("ui-design", "request turned out backend-only")
    assert lc.state["phases"]["ui-design"]["status"] == "na"


def test_close_requires_resolution_and_gate(lc, lifecycle_module):
    lc.init("x")
    run_to(lc, "post-release")
    complete_phase(lc, "post-release")
    with pytest.raises(lifecycle_module.LifecycleError, match="gate 'close'"):
        lc.close()
    lc.decide_gate("close", "approved")
    result = lc.close()
    assert result["status"] == "done"
    assert lc.state["status"] == "done"


def test_state_persists_across_instances(lifecycle_module, tmp_path, registry):
    first = lifecycle_module.Lifecycle(tmp_path, registry)
    first.init("persist me")
    first.phase_start("intake")
    second = lifecycle_module.Lifecycle(tmp_path, registry)
    assert second.state["run_id"] == first.state["run_id"]
    assert second.resume()["action"] == "continue"


def test_resume_reports_next_action(lc):
    lc.init("x")
    assert lc.resume()["action"] == "start"
    lc.phase_start("intake")
    resumed = lc.resume()
    assert resumed["action"] == "continue"
    assert "baseline.md" in resumed["missing_artifacts"]
    complete_phase(lc, "intake")
    complete_phase(lc, "plan")
    assert lc.resume()["action"] == "await-approval"
    assert lc.resume()["gate"] == "plan"


def test_registry_coverage(lc, registry):
    skill_dirs = {path.parent.name for path in REPO_ROOT.glob("*/SKILL.md")}
    for phase in registry["phases"]:
        assert phase["skill"] in skill_dirs, f"phase {phase['name']} owned by unknown skill"
        assert phase["artifacts"], f"phase {phase['name']} declares no artifacts"
    gate_phases = {phase["name"] for phase in registry["phases"]}
    for gate in registry["gates"]:
        assert gate["after_phase"] in gate_phases
    for capability in registry["capabilities"].values():
        assert capability["phase"] in gate_phases
        assert capability["skill"] in skill_dirs


def run_through_review(lc):
    for name in ("intake", "plan", "build", "verify", "review"):
        complete_phase(lc, name)
        gate = lc.phases_by_name[name].get("gate")
        if gate:
            lc.decide_gate(gate, "approved")


def test_rework_resets_phases_and_gates(lc):
    lc.init("x")
    run_through_review(lc)
    result = lc.rework("build", "review findings F1,F3")
    assert result["reset_phases"] == [
        "build", "verify", "review", "docs", "release-ready", "deploy", "post-release",
    ]
    assert "review" in result["reset_gates"]
    assert lc.state["gates"]["plan"]["status"] == "approved"
    assert lc.state["gates"]["review"]["status"] == "pending"
    assert all(lc.state["phases"][name]["status"] == "pending" for name in result["reset_phases"])
    assert lc.state["reworks"][0]["reason"] == "review findings F1,F3"
    assert lc.phase_start("build")["phase"] == "build"


def test_rework_requires_reason(lc, lifecycle_module):
    lc.init("x")
    complete_phase(lc, "intake")
    with pytest.raises(lifecycle_module.LifecycleError, match="requires a reason"):
        lc.rework("intake", "")


def test_rework_pending_phase_rejected(lc, lifecycle_module):
    lc.init("x")
    with pytest.raises(lifecycle_module.LifecycleError, match="Nothing to rework"):
        lc.rework("docs", "because")


def test_rework_preserves_evidence(lc):
    lc.init("x")
    complete_phase(lc, "intake")
    before = len(lc.evidence())
    lc.rework("intake", "re-do baseline with updated constraints")
    assert len(lc.evidence()) == before
    assert lc.state["phases"]["intake"]["status"] == "pending"


def test_rework_invalidates_stale_evidence(lc, lifecycle_module):
    lc.init("x")
    complete_phase(lc, "intake")
    lc.rework("intake", "stale-evidence check")
    lc.phase_start("intake")
    with pytest.raises(lifecycle_module.VerifyError) as excinfo:
        lc.verify("intake")
    assert any("baseline.md" in error for error in excinfo.value.errors)
    lc.record("intake", "baseline.md", summary="fresh baseline for new epoch")
    lc.phase_start("intake")
    assert lc.verify("intake")["status"] == "completed"


def test_force_init_scopes_evidence_to_new_run(lc, lifecycle_module):
    lc.init("first run")
    complete_phase(lc, "intake")
    first_run_id = lc.state["run_id"]
    lc.init("second run", force=True)
    assert lc.state["run_id"] != first_run_id
    lc.phase_start("intake")
    with pytest.raises(lifecycle_module.VerifyError):
        lc.verify("intake")
    lc.record("intake", "baseline.md", summary="new run baseline")
    lc.phase_start("intake")
    assert lc.verify("intake")["status"] == "completed"


def test_resume_suggests_rework_after_gate_rejection(lc):
    lc.init("x")
    complete_phase(lc, "intake")
    complete_phase(lc, "plan")
    lc.decide_gate("plan", "rejected", reason="scope unclear")
    resumed = lc.resume()
    assert resumed["action"] == "rework"
    assert resumed["gate"] == "plan"
    assert resumed["phase"] == "plan"


def test_cli_json_output(tmp_path):
    completed = subprocess.run(
        [sys.executable, str(LIFECYCLE_PATH), "init", "CLI smoke", "--repo", str(tmp_path), "--json"],
        capture_output=True, text=True, check=False,
    )
    assert completed.returncode == 0, completed.stderr
    payload = json.loads(completed.stdout)
    assert payload["ok"] is True
    assert payload["result"]["next"]["phase"] == "intake"

    started = subprocess.run(
        [sys.executable, str(LIFECYCLE_PATH), "phase", "start", "intake", "--repo", str(tmp_path), "--json"],
        capture_output=True, text=True, check=False,
    )
    assert started.returncode == 0, started.stderr

    failed = subprocess.run(
        [sys.executable, str(LIFECYCLE_PATH), "verify", "intake", "--repo", str(tmp_path), "--json"],
        capture_output=True, text=True, check=False,
    )
    assert failed.returncode == 1
    payload = json.loads(failed.stdout)
    assert payload["ok"] is False
    assert any("baseline.md" in error for error in payload["errors"])

    blocked = subprocess.run(
        [sys.executable, str(LIFECYCLE_PATH), "approve", "plan", "--repo", str(tmp_path), "--json"],
        capture_output=True, text=True, check=False,
    )
    assert blocked.returncode == 2
    assert "after phase 'plan' completes" in json.loads(blocked.stdout)["error"]