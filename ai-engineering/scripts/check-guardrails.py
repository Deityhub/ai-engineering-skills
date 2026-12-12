#!/usr/bin/env python3
"""Check JSONL model outputs against basic schema and secret/PII patterns."""

import argparse
import json
import re
from pathlib import Path

PATTERNS = {
    "private-key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "api-key": r"(?i)(api[_-]?key|secret|token)\s*[:=]\s*[A-Za-z0-9_/+=.-]{20,}",
    "email": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    parser.add_argument("--required-fields", nargs="*", default=[])
    args = parser.parse_args()
    findings = []
    for line_number, line in enumerate(Path(args.input).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            findings.append({"line": line_number, "rule": "valid-json", "detail": str(exc)})
            continue
        for field in args.required_fields:
            if field not in row:
                findings.append({"line": line_number, "rule": "required-field", "detail": field})
        text = json.dumps(row)
        for name, pattern in PATTERNS.items():
            if re.search(pattern, text):
                findings.append({"line": line_number, "rule": name, "detail": "sensitive pattern detected"})
    report = {"findings": findings, "count": len(findings)}
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print("# Guardrail Report")
        for finding in findings:
            print(f"- line {finding['line']}: {finding['rule']} — {finding['detail']}")
        if not findings:
            print("- No findings")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
