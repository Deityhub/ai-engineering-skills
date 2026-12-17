#!/usr/bin/env python3
"""Check that declared analytics events exist in source code or config.

Reads an events file (JSON: a list of event names, or objects with a "name"
field, or {"events": [...]}) and searches the given source directories for each
event name as a literal string. Exits 1 and lists missing events when any
declared event is not found.
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

SKIP_DIRS = {".git", "node_modules", "dist", "build", "vendor", "__pycache__", ".venv", "venv", ".mypy_cache", ".pytest_cache", "coverage", ".next", "target"}
TEXT_SUFFIXES = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rb", ".java", ".kt", ".swift", ".dart", ".rs", ".php", ".vb", ".html", ".json", ".yaml", ".yml", ".toml", ".md"}


def load_event_names(path: Path) -> List[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("events", [])
    names = []
    for item in data:
        if isinstance(item, str):
            names.append(item)
        elif isinstance(item, dict) and isinstance(item.get("name"), str):
            names.append(item["name"])
        else:
            raise ValueError(f"Unsupported event entry in {path}: {item!r}")
    if not names:
        raise ValueError(f"No event names found in {path}")
    return names


def candidate_files(root: Path, exclude: Optional[Path] = None) -> List[Path]:
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in filenames:
            path = Path(dirpath) / filename
            if path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            if exclude is not None and path.resolve() == exclude:
                continue
            files.append(path)
    return sorted(files)


def find_events(names: List[str], files: List[Path]) -> dict:
    found = {name: [] for name in names}
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for name in names:
            if name in text:
                found[name].append(str(path))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify declared analytics events exist in source")
    parser.add_argument("--events", required=True, type=Path, help="JSON file declaring event names")
    parser.add_argument("--dir", action="append", required=True, help="Source directory to search (repeatable)")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()
    try:
        names = load_event_names(args.events)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    events_path = args.events.resolve()
    files = []
    for directory in args.dir:
        root = Path(directory)
        if not root.is_dir():
            print(f"Error: not a directory: {root}", file=sys.stderr)
            return 2
        files.extend(candidate_files(root, exclude=events_path))
    found = find_events(names, files)
    missing = [name for name in names if not found[name]]
    if args.format == "json":
        print(json.dumps({"declared": len(names), "missing": missing, "found": found}, indent=2))
    else:
        print(f"Declared events: {len(names)}; missing: {len(missing)}")
        for name in missing:
            print(f"  MISSING: {name}")
        for name in names:
            if found[name]:
                print(f"  ok: {name} ({len(found[name])} file(s))")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())