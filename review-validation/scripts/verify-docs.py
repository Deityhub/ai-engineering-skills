#!/usr/bin/env python3
"""Detect drift between documented Python scripts/flags and --help."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def extract_commands(text):
    commands = []
    for line in text.splitlines():
        match = re.search(r"(?:python3?\s+)?((?:scripts?/|[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.py)\b([^`\n]*)", line)
        if match:
            commands.append((match.group(1), match.group(2)))
    return commands


def render(items, fmt):
    if fmt == "json":
        print(json.dumps(items, indent=2))
        return
    print("# Documentation Drift Report")
    if not items:
        print("\nNo script references found.")
        return
    for item in items:
        status = "PASS" if item["status"] == "pass" else "FAIL"
        print(f"- {status} `{item['document']}:{item['line']}` — `{item['script']}`")
        for detail in item["details"]:
            print(f"  - {detail}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    items = []
    documents = list(root.rglob("README.md")) + list(root.rglob("PORTABILITY.md"))
    for document in sorted(set(documents)):
        text = document.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), 1):
            match = re.search(r"(?:python3?\s+)?((?:scripts?/|[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.py)\b([^`\n]*)", line)
            if not match:
                continue
            script_ref, tail = match.groups()
            script = (document.parent / script_ref).resolve()
            if not script.exists():
                candidate = root / script_ref
                if candidate.exists():
                    script = candidate
            details = []
            status = "pass"
            if not script.exists():
                status = "fail"
                details.append("documented script does not exist")
            else:
                try:
                    result = subprocess.run([sys.executable, str(script), "--help"], capture_output=True, text=True, timeout=15)
                except Exception as exc:
                    status = "fail"
                    details.append(f"--help failed to execute: {exc}")
                else:
                    help_text = result.stdout + result.stderr
                    if result.returncode != 0:
                        status = "fail"
                        details.append(f"--help exit code {result.returncode}")
                    flags = set(re.findall(r"--[A-Za-z0-9][A-Za-z0-9-]*", tail))
                    missing = sorted(flag for flag in flags if flag not in help_text)
                    if missing:
                        status = "fail"
                        details.append("flags missing from --help: " + ", ".join(missing))
            items.append({
                "document": str(document.relative_to(root)),
                "line": number,
                "script": script_ref,
                "status": status,
                "details": details or ["script exists; documented flags appear in --help"],
            })
    render(items, args.format)
    return 1 if any(item["status"] == "fail" for item in items) else 0


if __name__ == "__main__":
    raise SystemExit(main())
