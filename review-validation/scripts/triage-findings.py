#!/usr/bin/env python3
"""Generate severity-grouped review feedback with fix prompts and validate triage decisions.

Reads structured review findings (JSON), produces a markdown feedback report grouped by
severity with a copy-pasteable fix prompt per finding, and — when decisions are supplied —
validates the user's fix/ignore/defer choices and recommends a verdict.

Policy: every finding needs exactly one decision; critical findings may only be marked
"fix"; ignore/defer require a reason. Exit codes: 0 ok, 1 policy violation, 2 usage/IO error.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

SEVERITIES = ["critical", "major", "minor", "nit"]
DECISIONS = ["fix", "ignore", "defer"]
REQUIRED_FINDING_FIELDS = ("id", "severity", "category", "title", "file", "line", "description", "suggested_fix")


class TriageError(Exception):
    """Usage or IO error (exit 2)."""


class PolicyError(Exception):
    """Decision policy violation (exit 1)."""


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise TriageError(f"Cannot read JSON from {path}: {exc}") from exc


def normalize_findings(document: Any) -> List[Dict[str, Any]]:
    findings = document.get("findings") if isinstance(document, dict) else document
    if not isinstance(findings, list) or not findings:
        raise TriageError("Findings file must contain a non-empty 'findings' array")
    normalized = []
    seen_ids = set()
    for index, finding in enumerate(findings, 1):
        if not isinstance(finding, dict):
            raise TriageError(f"Finding #{index} must be an object")
        missing = [field for field in REQUIRED_FINDING_FIELDS if field not in finding]
        if missing:
            raise TriageError(f"Finding #{index} missing fields: {', '.join(missing)}")
        finding_id = str(finding["id"])
        if not finding_id or finding_id in seen_ids:
            raise TriageError(f"Finding #{index} has empty or duplicate id: {finding_id!r}")
        seen_ids.add(finding_id)
        if finding["severity"] not in SEVERITIES:
            raise TriageError(f"Finding {finding_id}: unknown severity {finding['severity']!r}")
        normalized.append(finding)
    return normalized


def normalize_decisions(document: Any, findings: List[Dict[str, Any]]) -> Dict[str, Dict[str, str]]:
    decisions_doc = document.get("decisions") if isinstance(document, dict) else document
    if not isinstance(decisions_doc, list):
        raise TriageError("Decisions file must contain a 'decisions' array")
    known = {str(f["id"]) for f in findings}
    by_id: Dict[str, Dict[str, str]] = {}
    for index, decision in enumerate(decisions_doc, 1):
        if not isinstance(decision, dict):
            raise TriageError(f"Decision #{index} must be an object")
        finding_id = str(decision.get("id", ""))
        if finding_id not in known:
            raise PolicyError(f"Decision #{index} references unknown finding id: {finding_id!r}")
        if finding_id in by_id:
            raise PolicyError(f"Duplicate decision for finding {finding_id}")
        choice = decision.get("decision")
        if choice not in DECISIONS:
            raise TriageError(f"Decision for {finding_id}: unknown choice {choice!r} (use fix/ignore/defer)")
        reason = (decision.get("reason") or "").strip()
        if choice in ("ignore", "defer") and not reason:
            raise PolicyError(f"Decision for {finding_id}: '{choice}' requires a reason")
        by_id[finding_id] = {"decision": choice, "reason": reason}
    missing = sorted(known - set(by_id))
    if missing:
        raise PolicyError(f"No decision recorded for: {', '.join(missing)}")
    for finding in findings:
        finding_id = str(finding["id"])
        choice = by_id[finding_id]["decision"]
        if finding["severity"] == "critical" and choice != "fix":
            raise PolicyError(
                f"Critical finding {finding_id} may only be marked 'fix' "
                f"(got '{choice}'); criticals block the verdict until resolved"
            )
    return by_id


def fix_prompt(finding: Dict[str, Any]) -> str:
    location = f"{finding['file']}:{finding['line']}"
    lines = [
        f"#### Fix prompt — {finding['id']} ({finding['severity']}) · {location}",
        "",
        "```",
        f"Fix review finding {finding['id']} without changing unrelated code.",
        f"Finding: {finding['title']}",
        f"Details: {finding['description']}",
        f"Suggested fix: {finding['suggested_fix']}",
        "Acceptance: the finding is resolved; run the project's tests/lint and record results.",
        "Constraint: do not address other findings; if the fix requires broader changes,",
        "stop and report instead of expanding scope.",
        "```",
    ]
    return "\n".join(lines)


def recommended_verdict(findings: List[Dict[str, Any]], decisions: Dict[str, Dict[str, str]]) -> Tuple[str, List[str]]:
    """Single source of truth for the post-triage verdict recommendation.

    Criticals may only be decided "fix" (policy enforced upstream), so the
    recommendation reflects the post-fix state; ignored/deferred majors cap
    the verdict at pass-with-caveats.
    """
    caveat_majors = [
        str(f["id"]) for f in findings
        if f["severity"] == "major" and decisions[str(f["id"])]["decision"] in ("ignore", "defer")
    ]
    verdict = "pass-with-caveats" if caveat_majors else "pass"
    return verdict, caveat_majors


def render_report(findings: List[Dict[str, Any]], decisions: Dict[str, Dict[str, str]] = None) -> str:
    lines = ["# Review Feedback", ""]
    counts = {severity: 0 for severity in SEVERITIES}
    for finding in findings:
        counts[finding["severity"]] += 1
    lines.append(
        f"Findings: {len(findings)} total — "
        + ", ".join(f"{counts[s]} {s}" for s in SEVERITIES if counts[s])
    )
    lines.append("")
    if decisions is not None:
        verdict, _ = recommended_verdict(findings, decisions)
        lines.append(f"**Recommended verdict (after fixes are applied and re-verified): `{verdict}`**")
        lines.append("")
    for severity in SEVERITIES:
        group = [f for f in findings if f["severity"] == severity]
        if not group:
            continue
        lines.append(f"## {severity.capitalize()} ({len(group)})")
        lines.append("")
        for finding in group:
            decision_note = ""
            if decisions is not None:
                choice = decisions[str(finding["id"])]
                decision_note = f" — **{choice}**"
                if choice["reason"]:
                    decision_note += f" ({choice['reason']})"
            lines.append(f"### {finding['id']}: {finding['title']}{decision_note}")
            lines.append(f"- **Location**: `{finding['file']}:{finding['line']}`")
            lines.append(f"- **Category**: {finding['category']}")
            lines.append(f"- **Description**: {finding['description']}")
            if finding.get("evidence"):
                lines.append(f"- **Evidence**: {finding['evidence']}")
            lines.append(f"- **Suggested fix**: {finding['suggested_fix']}")
            lines.append("")
            lines.append(fix_prompt(finding))
            lines.append("")
    if decisions is not None:
        pending_fixes = [str(f["id"]) for f in findings if decisions[str(f["id"])]["decision"] == "fix"]
        if pending_fixes:
            lines.append("## Next step")
            lines.append("")
            lines.append(
                f"Route fixes through the lifecycle: `ai-engineering-company/scripts/lifecycle.py "
                f"rework build --reason \"review findings {','.join(pending_fixes)}\"`, then re-run "
                "verify and review. The review gate stays closed until no critical remains."
            )
            lines.append("")
    return "\n".join(lines)


def summarize(findings: List[Dict[str, Any]], decisions: Dict[str, Dict[str, str]] = None) -> Dict[str, Any]:
    counts = {severity: sum(1 for f in findings if f["severity"] == severity) for severity in SEVERITIES}
    summary = {
        "ok": True,
        "counts": counts,
        "finding_ids": [str(f["id"]) for f in findings],
    }
    if decisions is not None:
        verdict, caveat_majors = recommended_verdict(findings, decisions)
        summary["decisions"] = {fid: d["decision"] for fid, d in decisions.items()}
        summary["fix_required"] = [fid for fid, d in decisions.items() if d["decision"] == "fix"]
        summary["caveat_majors"] = caveat_majors
        summary["recommended_verdict"] = verdict
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate severity-grouped review feedback with fix prompts; validate triage decisions."
    )
    parser.add_argument("--findings", required=True, type=Path, help="Findings JSON file")
    parser.add_argument("--decisions", type=Path, help="Decisions JSON file (fix/ignore/defer per finding)")
    parser.add_argument("--report", type=Path, help="Write the markdown feedback report here")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Summary output format")
    args = parser.parse_args()
    try:
        findings = normalize_findings(load_json(args.findings))
        decisions = normalize_decisions(load_json(args.decisions), findings) if args.decisions else None
        report = render_report(findings, decisions)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(report, encoding="utf-8")
        summary = summarize(findings, decisions)
        if args.report:
            summary["report"] = str(args.report)
    except TriageError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except PolicyError as exc:
        print(f"Policy violation: {exc}", file=sys.stderr)
        return 1
    if args.format == "json":
        print(json.dumps(summary, indent=2))
    else:
        print(json.dumps(summary, indent=2))
        if args.report is None:
            print()
            print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())