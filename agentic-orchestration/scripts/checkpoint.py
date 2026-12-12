#!/usr/bin/env python3
"""Create, inspect, and resolve non-interactive human approval checkpoints."""

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict


def parse_duration(value: str) -> timedelta:
    match = re.fullmatch(r"([1-9]\d*)([smhd])", value)
    if not match:
        raise ValueError("Timeout must be a positive duration such as 30m, 4h, or 2d")
    amount = int(match.group(1))
    return amount * {
        "s": timedelta(seconds=1),
        "m": timedelta(minutes=1),
        "h": timedelta(hours=1),
        "d": timedelta(days=1),
    }[match.group(2)]


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def save(path: Path, record: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create or resume a human approval checkpoint")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--type", choices=["approval", "review", "information"], help="Create checkpoint type")
    mode.add_argument("--resume", type=Path, help="Checkpoint JSON file to inspect or resolve")
    parser.add_argument("--context", type=Path, help="Context text file for a new checkpoint")
    parser.add_argument("--timeout", default="4h", help="Timeout duration (default: 4h)")
    parser.add_argument("--timeout-action", choices=["reject", "escalate"], default="reject")
    parser.add_argument("--decision", choices=["approve", "reject", "escalate"], help="Decision when resuming")
    parser.add_argument("--output", type=Path, help="Checkpoint JSON path (required when creating)")
    args = parser.parse_args()

    try:
        now = datetime.now(timezone.utc)
        if args.type:
            if args.context is None or args.output is None:
                raise ValueError("Creating a checkpoint requires --context and --output")
            record = {
                "type": args.type,
                "context": args.context.read_text(encoding="utf-8"),
                "status": "pending",
                "created_at": now.isoformat(),
                "expires_at": (now + parse_duration(args.timeout)).isoformat(),
                "timeout_action": args.timeout_action,
                "decision": None,
            }
            target = args.output
        else:
            target = args.resume
            record = json.loads(target.read_text(encoding="utf-8"))
            if record.get("status") == "pending":
                if now >= parse_timestamp(record["expires_at"]):
                    record["status"] = "timed_out"
                    record["decision"] = record["timeout_action"]
                elif args.decision:
                    record["status"] = {
                        "approve": "approved",
                        "reject": "rejected",
                        "escalate": "escalated",
                    }[args.decision]
                    record["decision"] = args.decision
            elif args.decision:
                raise ValueError(f"Checkpoint is already resolved: {record.get('status')}")
        save(target, record)
        print(json.dumps(record, indent=2))
        return 0
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
