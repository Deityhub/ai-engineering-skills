"""Tests for check-instrumentation: self-match exclusion and missing-event detection."""

import json
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "check-instrumentation.py"


def run_script(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, check=False,
    )


def make_project(tmp_path, implemented):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text(
        "def track():\n    pass\n" + ("track_event('signup_completed')\n" if implemented else ""),
        encoding="utf-8",
    )
    events_dir = tmp_path / "analytics"
    events_dir.mkdir()
    events_path = events_dir / "events.json"
    events_path.write_text(json.dumps({"events": [{"name": "signup_completed"}]}), encoding="utf-8")
    return events_path


def test_events_file_inside_searched_dir_is_excluded(tmp_path):
    events_path = make_project(tmp_path, implemented=False)
    result = run_script(
        "--events", str(events_path), "--dir", str(tmp_path), "--format", "json",
    )
    assert result.returncode == 1, result.stdout
    payload = json.loads(result.stdout)
    assert payload["missing"] == ["signup_completed"]


def test_implemented_event_detected(tmp_path):
    events_path = make_project(tmp_path, implemented=True)
    result = run_script(
        "--events", str(events_path), "--dir", str(tmp_path / "src"), "--format", "json",
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["missing"] == []
    assert payload["found"]["signup_completed"]


def test_skip_dirs_pruned(tmp_path):
    events_path = make_project(tmp_path, implemented=False)
    junk = tmp_path / "node_modules" / "pkg"
    junk.mkdir(parents=True)
    (junk / "index.js").write_text("track_event('signup_completed')", encoding="utf-8")
    result = run_script(
        "--events", str(events_path), "--dir", str(tmp_path), "--format", "json",
    )
    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert all("node_modules" not in path for paths in payload["found"].values() for path in paths)