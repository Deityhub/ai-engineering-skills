#!/usr/bin/env python3
"""Execute a documented command list with destructive-command safeguards."""

import argparse
import json
import re
import shlex
import subprocess
from pathlib import Path

DESTRUCTIVE = (
    r"\brm\s+-rf\b", r"\bgit\s+(add|commit|push|reset\s+--hard|clean\b)",
    r"\bterraform\s+(apply|destroy)\b", r"\bkubectl\s+delete\b",
    r"\bdocker\s+(rm|rmi|system\s+prune)\b",
)


def render(results, fmt):
    if fmt == "json":
        print(json.dumps(results, indent=2))
        return
    print("# Command Verification")
    for item in results:
        print(f"- `{item['command']}`")
        print(f"  - exit: {item['exit_code']}; dry_run: {item['dry_run']}")
        if item["output"]:
            print("  - output:")
            print("\n".join("    " + line for line in item["output"].splitlines()[:10]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--allow-destructive", action="store_true")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()
    path = Path(args.file)
    if not path.exists():
        raise SystemExit(f"command file not found: {path}")
    results = []
    failed = False
    for raw in path.read_text(encoding="utf-8").splitlines():
        command = raw.strip()
        if not command or command.startswith("#"):
            continue
        destructive = any(re.search(pattern, command, re.I) for pattern in DESTRUCTIVE)
        if destructive and not args.allow_destructive:
            results.append({"command": command, "exit_code": "blocked", "dry_run": args.dry_run,
                            "output": "blocked: destructive command requires --allow-destructive"})
            failed = True
            continue
        if args.dry_run:
            results.append({"command": command, "exit_code": "skipped", "dry_run": True, "output": ""})
            continue
        try:
            completed = subprocess.run(command, shell=True, capture_output=True, text=True,
                                       timeout=args.timeout)
            output = (completed.stdout + completed.stderr).strip()
            exit_code = completed.returncode
            if exit_code:
                failed = True
        except subprocess.TimeoutExpired as exc:
            output = "timeout after " + str(args.timeout) + " seconds"
            exit_code = "timeout"
            failed = True
        except Exception as exc:
            output = str(exc)
            exit_code = "error"
            failed = True
        results.append({"command": command, "exit_code": exit_code, "dry_run": False,
                        "output": "\n".join(output.splitlines()[:20])})
    render(results, args.format)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
