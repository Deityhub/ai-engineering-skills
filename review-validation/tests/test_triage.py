"""Tests for review-findings triage: report generation and decision policy."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "triage-findings.py"

FINDINGS = {
    "findings": [
        {
            "id": "F1",
            "severity": "critical",
            "category": "correctness",
            "title": "Off-by-one drops the last record",
            "file": "src/report.py",
            "line": 42,
            "description": "Loop uses range(len(rows) - 1).",
            "evidence": "read src/report.py:38-45",
            "suggested_fix": "Use range(len(rows)) and add a single-row regression test.",
        },
        {
            "id": "F2",
            "severity": "major",
            "category": "performance",
            "title": "N+1 query in report builder",
            "file": "src/report.py",
            "line": 7,
            "description": "One query per row.",
            "suggested_fix": "Batch the query.",
        },
        {
            "id": "F3",
            "severity": "nit",
            "category": "readability",
            "title": "Ambiguous variable name",
            "file": "src/util.py",
            "line": 1,
            "description": "d holds the parsed rows.",
            "suggested_fix": "Rename to rows.",
        },
    ]
}


def write_json(path: Path, payload) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def run_script(tmp_path, *extra_args, findings=None):
    findings_path = write_json(tmp_path / "findings.json", findings or FINDINGS)
    command = [sys.executable, str(SCRIPT), "--findings", str(findings_path), *extra_args]
    return subprocess.run(command, capture_output=True, text=True, check=False)


def decisions_path(tmp_path, decisions):
    return write_json(tmp_path / "decisions.json", {"decisions": decisions})


def test_report_generation(tmp_path):
    report = tmp_path / "feedback.md"
    result = run_script(tmp_path, "--report", str(report), "--format", "json")
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["counts"] == {"critical": 1, "major": 1, "minor": 0, "nit": 1}
    content = report.read_text(encoding="utf-8")
    assert "Fix prompt — F1 (critical)" in content
    assert "src/report.py:42" in content
    assert "## Critical" in content


def test_all_fix_recommends_pass(tmp_path):
    decisions = decisions_path(tmp_path, [
        {"id": "F1", "decision": "fix"},
        {"id": "F2", "decision": "fix"},
        {"id": "F3", "decision": "ignore", "reason": "cosmetic"},
    ])
    result = run_script(tmp_path, "--decisions", str(decisions), "--format", "json")
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["recommended_verdict"] == "pass"
    assert summary["fix_required"] == ["F1", "F2"]


def test_critical_ignore_is_policy_violation(tmp_path):
    decisions = decisions_path(tmp_path, [
        {"id": "F1", "decision": "ignore", "reason": "we accept the risk"},
        {"id": "F2", "decision": "fix"},
        {"id": "F3", "decision": "fix"},
    ])
    result = run_script(tmp_path, "--decisions", str(decisions), "--format", "json")
    assert result.returncode == 1
    assert "critical" in result.stderr.lower()


def test_ignore_without_reason_fails(tmp_path):
    decisions = decisions_path(tmp_path, [
        {"id": "F1", "decision": "fix"},
        {"id": "F2", "decision": "fix"},
        {"id": "F3", "decision": "ignore"},
    ])
    result = run_script(tmp_path, "--decisions", str(decisions), "--format", "json")
    assert result.returncode == 1
    assert "reason" in result.stderr.lower()


def test_missing_decision_fails(tmp_path):
    decisions = decisions_path(tmp_path, [
        {"id": "F1", "decision": "fix"},
        {"id": "F2", "decision": "fix"},
    ])
    result = run_script(tmp_path, "--decisions", str(decisions), "--format", "json")
    assert result.returncode == 1
    assert "F3" in result.stderr


def test_unknown_decision_id_fails(tmp_path):
    decisions = decisions_path(tmp_path, [
        {"id": "F1", "decision": "fix"},
        {"id": "F2", "decision": "fix"},
        {"id": "F3", "decision": "fix"},
        {"id": "F9", "decision": "fix"},
    ])
    result = run_script(tmp_path, "--decisions", str(decisions), "--format", "json")
    assert result.returncode == 1
    assert "F9" in result.stderr


def test_deferred_major_caps_verdict(tmp_path):
    decisions = decisions_path(tmp_path, [
        {"id": "F1", "decision": "fix"},
        {"id": "F2", "decision": "defer", "reason": "ticket PERF-123"},
        {"id": "F3", "decision": "fix"},
    ])
    result = run_script(tmp_path, "--decisions", str(decisions), "--format", "json")
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["recommended_verdict"] == "pass-with-caveats"
    assert summary["caveat_majors"] == ["F2"]


def test_malformed_findings_rejected(tmp_path):
    broken = {"findings": [{"id": "F1", "severity": "critical"}]}
    result = run_script(tmp_path, "--format", "json", findings=broken)
    assert result.returncode == 2
    assert "missing fields" in result.stderr.lower()