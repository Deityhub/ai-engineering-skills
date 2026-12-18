"""Tests for run-dag.py: concurrent ready-set execution, drain, checkpoints, resume."""

import hashlib
import json
import signal
import subprocess
import sys
import time
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = TESTS_DIR.parent
RUN_DAG_PATH = SKILL_ROOT / "scripts" / "run-dag.py"


def run_dag(tmp_path, dag, *extra):
    dag_path = tmp_path / "dag.json"
    dag_path.write_text(json.dumps(dag), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(RUN_DAG_PATH), "--dag", str(dag_path), *extra],
        capture_output=True, text=True, check=False,
    )
    state_path = tmp_path / "dag.json.state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else None
    return result, state


SLEEP = 0.4


def test_ready_nodes_launch_concurrently(tmp_path):
    dag = {"nodes": [
        {"id": "a", "command": ["sh", "-c", f"sleep {SLEEP}; echo a"]},
        {"id": "b", "command": ["sh", "-c", f"sleep {SLEEP}; echo b"]},
        {"id": "c", "command": ["sh", "-c", "echo c"], "dependencies": ["a", "b"]},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 0, result.stderr
    assert state["status"] == "completed"
    a, b = state["completed"]["a"], state["completed"]["b"]
    assert a["started_at"] < b["finished_at"] and b["started_at"] < a["finished_at"]
    assert set(state["completed"]) == {"a", "b", "c"}


def test_dependency_order_respected(tmp_path):
    dag = {"nodes": [
        {"id": "a", "command": ["sh", "-c", "echo a"]},
        {"id": "b", "command": ["sh", "-c", "echo b"], "dependencies": ["a"]},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 0, result.stderr
    assert state["completed"]["b"]["started_at"] >= state["completed"]["a"]["finished_at"]


def test_failure_drains_siblings_and_stops_launching(tmp_path):
    dag = {"nodes": [
        {"id": "fail", "command": ["sh", "-c", "exit 3"]},
        {"id": "slow", "command": ["sh", "-c", f"sleep {SLEEP}; echo done"]},
        {"id": "after", "command": ["sh", "-c", "echo after"], "dependencies": ["fail"]},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 1
    assert state["status"] == "failed"
    assert state["failed_node"] == "fail"
    assert state["failed_nodes"] == ["fail"]
    # The in-flight sibling finished and recorded (drain, not cancel)...
    assert state["completed"]["slow"]["returncode"] == 0
    # ...but nothing launched after the failure was observed.
    assert "after" not in state["completed"]


def test_checkpoint_pauses_until_approved(tmp_path):
    dag = {"nodes": [
        {"id": "cp", "command": ["sh", "-c", "echo cp"], "checkpoint": True},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 1
    assert state["status"] == "awaiting_approval"
    assert state["pending_checkpoint"] == "cp"
    assert "cp" not in state["completed"]
    result, state = run_dag(tmp_path, dag, "--approve-checkpoint", "cp")
    assert result.returncode == 0, result.stderr
    assert state["status"] == "completed"
    assert state["completed"]["cp"]["returncode"] == 0


def test_checkpoint_does_not_block_independent_siblings(tmp_path):
    dag = {"nodes": [
        {"id": "sibling", "command": ["sh", "-c", f"sleep {SLEEP}; echo s"]},
        {"id": "cp", "command": ["sh", "-c", "echo cp"], "checkpoint": True},
        {"id": "merged", "command": ["sh", "-c", "echo m"], "dependencies": ["cp"]},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert state["status"] == "awaiting_approval"
    assert state["completed"]["sibling"]["returncode"] == 0
    result, state = run_dag(tmp_path, dag, "--approve-checkpoint", "cp")
    assert result.returncode == 0, result.stderr
    assert set(state["completed"]) == {"sibling", "cp", "merged"}


def test_resume_does_not_reexecute_completed_nodes(tmp_path):
    marker = tmp_path / "marker.txt"
    dag = {"nodes": [
        {"id": "once", "command": ["sh", "-c", f"echo x >> {marker}; echo ok"]},
        {"id": "boom", "command": ["sh", "-c", "exit 1"]},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 1 and state["status"] == "failed"
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 1
    assert marker.read_text(encoding="utf-8").count("x") == 1
    assert state["completed"]["once"]["returncode"] == 0


def test_max_parallel_serializes(tmp_path):
    dag = {"nodes": [
        {"id": "n1", "command": ["sh", "-c", f"sleep {SLEEP}; echo 1"]},
        {"id": "n2", "command": ["sh", "-c", f"sleep {SLEEP}; echo 2"]},
        {"id": "n3", "command": ["sh", "-c", f"sleep {SLEEP}; echo 3"]},
    ]}
    result, state = run_dag(tmp_path, dag, "--max-parallel", "1")
    assert result.returncode == 0, result.stderr
    intervals = sorted(
        (state["completed"][n]["started_at"], state["completed"][n]["finished_at"])
        for n in ("n1", "n2", "n3")
    )
    for (_, prev_end), (next_start, _) in zip(intervals, intervals[1:]):
        assert next_start >= prev_end


def test_agents_dir_provides_commands(tmp_path):
    agents_dir = tmp_path / "agents"
    agents_dir.mkdir()
    (agents_dir / "worker.json").write_text(
        json.dumps({"command": ["sh", "-c", "echo from-agent"]}), encoding="utf-8"
    )
    dag = {"nodes": [{"id": "w", "agent_type": "worker", "dependencies": []}]}
    result, state = run_dag(tmp_path, dag, "--agents-dir", str(agents_dir))
    assert result.returncode == 0, result.stderr
    assert state["completed"]["w"]["stdout"].strip() == "from-agent"


def test_cycle_is_rejected(tmp_path):
    dag = {"nodes": [
        {"id": "a", "command": ["sh", "-c", "echo a"], "dependencies": ["b"]},
        {"id": "b", "command": ["sh", "-c", "echo b"], "dependencies": ["a"]},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 2
    assert "cycle" in result.stderr


def test_state_from_older_runner_loads(tmp_path):
    import hashlib
    dag = {"nodes": [
        {"id": "a", "command": ["sh", "-c", "echo a"]},
        {"id": "b", "command": ["sh", "-c", "echo b"], "dependencies": ["a"]},
    ]}
    dag_path = tmp_path / "dag.json"
    dag_path.write_text(json.dumps(dag), encoding="utf-8")
    digest = hashlib.sha256(json.dumps(dag, sort_keys=True).encode("utf-8")).hexdigest()
    (tmp_path / "dag.json.state.json").write_text(json.dumps({
        "dag_sha256": digest,
        "status": "running",
        "completed": {"a": {"command": ["sh", "-c", "echo a"], "returncode": 0,
                            "stdout": "a\n", "stderr": "", "output": "a\n"}},
    }), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(RUN_DAG_PATH), "--dag", str(dag_path)],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    state = json.loads((tmp_path / "dag.json.state.json").read_text(encoding="utf-8"))
    assert state["status"] == "completed"
    assert state["completed"]["b"]["returncode"] == 0


def test_output_files_written(tmp_path):
    dag = {"nodes": [
        {"id": "a", "command": ["sh", "-c", "echo stdout-line; echo stderr-line >&2"]},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 0, result.stderr
    entry = state["completed"]["a"]
    assert Path(entry["stdout_file"]).read_text(encoding="utf-8").strip() == "stdout-line"
    assert Path(entry["stderr_file"]).read_text(encoding="utf-8").strip() == "stderr-line"


def test_checkpoint_key_cleared_after_approval(tmp_path):
    dag = {"nodes": [
        {"id": "cp", "command": ["sh", "-c", "echo cp"], "checkpoint": True},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert state["status"] == "awaiting_approval"
    assert state["pending_checkpoint"] == "cp"
    result, state = run_dag(tmp_path, dag, "--approve-checkpoint", "cp")
    assert result.returncode == 0, result.stderr
    assert state["status"] == "completed"
    assert "pending_checkpoint" not in state


def test_failure_keys_cleared_after_successful_resume(tmp_path):
    marker = tmp_path / "retry"
    dag = {"nodes": [
        {"id": "once", "command": ["sh", "-c", "echo ok"]},
        {"id": "boom", "command": ["sh", "-c", f"test -f {marker} && exit 0 || exit 1"]},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 1 and state["status"] == "failed"
    marker.touch()
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 0, result.stderr
    assert state["status"] == "completed"
    assert "failed_node" not in state and "failed_nodes" not in state


def test_midlaunch_config_error_launches_nothing(tmp_path):
    marker = tmp_path / "marker.txt"
    dag = {"nodes": [
        {"id": "aaa", "command": ["sh", "-c", f"echo done > {marker}"]},
        {"id": "bbb", "agent_type": "no-such-agent", "dependencies": []},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 2
    assert not marker.exists()
    assert state is not None and state["completed"] == {}


def test_error_path_terminates_grandchildren(tmp_path):
    import time as _time
    gpid = tmp_path / "gpid.txt"
    dag = {"nodes": [
        {"id": "fast", "command": ["sh", "-c", "echo ok"]},
        {"id": "slow", "command": ["sh", "-c", f"sleep 30 & echo $! > {gpid}; wait"]},
        # Depends on "fast", so its configuration error surfaces in the iteration
        # after "slow" is already in flight.
        {"id": "bad", "agent_type": "no-such-agent", "dependencies": ["fast"]},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 2
    _time.sleep(0.3)
    pid = int(gpid.read_text(encoding="utf-8").strip())
    check = subprocess.run(["ps", "-p", str(pid)], capture_output=True, text=True)
    assert check.returncode != 0 or str(pid) not in check.stdout


def test_legacy_failed_node_requeued_on_resume(tmp_path):
    marker = tmp_path / "marker.txt"
    dag = {"nodes": [
        {"id": "a", "command": ["sh", "-c", f"echo x >> {marker}; echo ok"]},
        {"id": "b", "command": ["sh", "-c", "echo b"], "dependencies": ["a"]},
    ]}
    dag_path = tmp_path / "dag.json"
    dag_path.write_text(json.dumps(dag), encoding="utf-8")
    digest = hashlib.sha256(json.dumps(dag, sort_keys=True).encode("utf-8")).hexdigest()
    (tmp_path / "dag.json.state.json").write_text(json.dumps({
        "dag_sha256": digest,
        "status": "failed",
        "failed_node": "a",
        "failed_nodes": ["a"],
        "completed": {"a": {"command": ["sh", "-c", "echo ok"], "returncode": 1,
                            "stdout": "", "stderr": "", "output": ""}},
    }), encoding="utf-8")
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 0, result.stderr
    # The legacy failed entry must be retried, not trusted as a success.
    assert marker.read_text(encoding="utf-8").count("x") == 1
    assert state["status"] == "completed"
    assert "failed_node" not in state and "failed_nodes" not in state


def test_sigterm_persists_state_and_reaps(tmp_path):
    dag = {"nodes": [{"id": "slow", "command": ["sh", "-c", "sleep 5; echo x"]}]}
    dag_path = tmp_path / "dag.json"
    dag_path.write_text(json.dumps(dag), encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, str(RUN_DAG_PATH), "--dag", str(dag_path)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    time.sleep(0.6)
    proc.send_signal(signal.SIGTERM)
    proc.communicate(timeout=15)
    assert proc.returncode == 1
    state = json.loads((tmp_path / "dag.json.state.json").read_text(encoding="utf-8"))
    assert state["status"] == "interrupted"
    time.sleep(0.2)
    check = subprocess.run(["pgrep", "-fl", "sleep 5"], capture_output=True, text=True)
    assert check.returncode != 0 or "sleep 5" not in check.stdout


def test_sanitized_id_collision_rejected(tmp_path):
    dag = {"nodes": [
        {"id": "build:ui", "command": ["sh", "-c", "echo 1"]},
        {"id": "build_ui", "command": ["sh", "-c", "echo 2"]},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 2
    assert "sanitize" in result.stderr


def test_awaiting_resume_clears_failure_keys(tmp_path):
    flip = tmp_path / "failflag"
    dag = {"nodes": [
        {"id": "boom", "command": ["sh", "-c", f"test -f {flip} && echo ok || exit 1"]},
        {"id": "cp", "command": ["sh", "-c", "echo cp"], "checkpoint": True},
    ]}
    result, state = run_dag(tmp_path, dag)
    assert result.returncode == 1 and state["status"] == "failed"
    assert state["failed_node"] == "boom"
    flip.touch()
    result, state = run_dag(tmp_path, dag)
    # boom retries and succeeds; the run then pauses at the checkpoint and the
    # stale failure keys from the previous run must be gone.
    assert state["status"] == "awaiting_approval"
    assert "failed_node" not in state and "failed_nodes" not in state


def test_sigterm_ignoring_node_escalated_to_kill(tmp_path):
    gpid = tmp_path / "gpid.txt"
    dag = {"nodes": [
        {"id": "fast", "command": ["sh", "-c", "echo ok"]},
        {"id": "stubborn", "command": ["sh", "-c", f"sleep 30 & echo $! > {gpid}; trap '' TERM; wait"]},
        {"id": "bad", "agent_type": "no-such-agent", "dependencies": ["fast"]},
    ]}
    start = time.monotonic()
    result, state = run_dag(tmp_path, dag)
    elapsed = time.monotonic() - start
    assert result.returncode == 2
    # SIGTERM is trapped; the SIGKILL escalation must bound the cleanup.
    assert elapsed < 15
    time.sleep(0.2)
    pid = int(gpid.read_text(encoding="utf-8").strip())
    check = subprocess.run(["ps", "-p", str(pid)], capture_output=True, text=True)
    assert check.returncode != 0 or str(pid) not in check.stdout


def test_second_signal_during_cleanup_still_persists_state(tmp_path):
    dag = {"nodes": [{"id": "stubborn", "command": ["sh", "-c", "trap '' TERM; sleep 30"]}]}
    dag_path = tmp_path / "dag.json"
    dag_path.write_text(json.dumps(dag), encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, str(RUN_DAG_PATH), "--dag", str(dag_path)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    time.sleep(0.6)
    proc.send_signal(signal.SIGTERM)  # starts cleanup: terminate + escalation wait
    time.sleep(0.3)
    proc.send_signal(signal.SIGTERM)  # must not abort the in-progress cleanup
    proc.communicate(timeout=20)
    assert proc.returncode == 1
    state = json.loads((tmp_path / "dag.json.state.json").read_text(encoding="utf-8"))
    assert state["status"] == "interrupted"


def test_negative_max_parallel_rejected(tmp_path):
    dag = {"nodes": [{"id": "a", "command": ["sh", "-c", "echo a"]}]}
    dag_path = tmp_path / "dag.json"
    dag_path.write_text(json.dumps(dag), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(RUN_DAG_PATH), "--dag", str(dag_path), "--max-parallel", "-1"],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 2