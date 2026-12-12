#!/usr/bin/env python3
"""Perform conservative CI/CD workflow hardening checks."""

import argparse
import json
import re
from pathlib import Path

CHECKS = [
    ("pull-request-secrets", r"pull_request_target|permissions\s*:\s*write-all",
     "PR workflows must not expose broad write permissions or secrets"),
    ("unpinned-actions", r"uses:\s*[^\s]+@(?![0-9a-f]{40})",
     "Third-party actions should be pinned to commit SHA"),
    ("self-hosted-runner", r"self-hosted",
     "Self-hosted runners require isolation and trust review"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", required=True)
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()
    root = Path(args.path)
    files = [root] if root.is_file() else sorted(root.rglob("*"))
    findings = []
    for path in files:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), 1):
            for rule, pattern, detail in CHECKS:
                if re.search(pattern, line, re.I):
                    findings.append({"file": str(path), "line": number, "rule": rule,
                                     "detail": detail, "snippet": line.strip()})
    report = {"findings": findings, "count": len(findings)}
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print("# CI/CD Hardening Report")
        for finding in findings:
            print(f"- `{finding['file']}:{finding['line']}` {finding['rule']} — {finding['detail']}")
        if not findings:
            print("- No findings by conservative checks")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
