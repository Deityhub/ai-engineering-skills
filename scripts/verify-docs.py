#!/usr/bin/env python3
"""Check documented skill-script options against each script's argparse help."""

import argparse
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_REFERENCE = re.compile(r'(?P<script>(?:[\w./-]+/)?scripts/[\w.-]+\.py)\b(?P<args>[^\n]*)')
DOCUMENTED_FLAG = re.compile(r'(?<![\w-])--?[A-Za-z][A-Za-z0-9-]*')
HELP_FLAG = re.compile(r'(?<![\w-])--?[A-Za-z][A-Za-z0-9-]*')


def script_path(root: Path, skill_dir: Path, reference: str) -> Path:
    candidates = (root / reference, skill_dir / reference)
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    raise FileNotFoundError(reference)


def supported_flags(script: Path, subcommand: str = "") -> Tuple[Set[str], Set[str]]:
    command = [sys.executable, str(script)]
    if subcommand:
        command.append(subcommand)
    command.append("--help")
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(f"{script}: --help exited {result.returncode}: {result.stderr.strip()}")
    help_text = result.stdout
    options = re.search(
        r'(?ms)^(?:options|optional arguments):\s*\n(.*?)(?:\n\S|\Z)',
        help_text,
    )
    if not options:
        raise RuntimeError(f"{script}: could not find argparse options in --help output")
    flags = set()
    value_flags = set()
    for line in options.group(1).splitlines():
        option_text = re.split(r'\s{2,}', line.strip(), maxsplit=1)[0]
        parts = option_text.replace(",", " ").split()
        for index, part in enumerate(parts):
            if not HELP_FLAG.fullmatch(part):
                continue
            flags.add(part)
            if index + 1 < len(parts) and not HELP_FLAG.fullmatch(parts[index + 1]):
                value_flags.add(part)
    return flags, value_flags


def verify(root: Path) -> Tuple[int, List[str]]:
    errors: List[str] = []
    checked = 0
    help_cache: Dict[Tuple[Path, str], Tuple[Set[str], Set[str]]] = {}
    skill_dirs = sorted(path.parent for path in root.glob("*/SKILL.md"))
    for skill_dir in skill_dirs:
        for doc_name in ("README.md", "PORTABILITY.md"):
            doc = skill_dir / doc_name
            if not doc.is_file():
                continue
            for line_number, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1):
                for match in SCRIPT_REFERENCE.finditer(line):
                    reference = match.group("script")
                    try:
                        script = script_path(root, skill_dir, reference)
                    except FileNotFoundError:
                        errors.append(f"{doc.relative_to(root)}:{line_number}: missing script {reference}")
                        continue
                    try:
                        tokens = shlex.split(match.group("args"))
                    except ValueError as exc:
                        errors.append(f"{doc.relative_to(root)}:{line_number}: cannot parse command: {exc}")
                        continue
                    subcommand = ""
                    if script.name == "generate-adr.py" and tokens and tokens[0] in {
                        "generate", "supersede", "list"
                    }:
                        subcommand = tokens[0]
                    elif script.name == "lifecycle.py" and tokens and tokens[0] in {
                        "init", "status", "resume", "runnable", "registry", "phase", "record",
                        "verify", "approve", "reject", "na", "rework", "close",
                    }:
                        subcommand = tokens[0]
                    cache_key = (script, subcommand)
                    try:
                        if cache_key not in help_cache:
                            help_cache[cache_key] = supported_flags(script, subcommand)
                        flags, value_flags = help_cache[cache_key]
                    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
                        errors.append(f"{doc.relative_to(root)}:{line_number}: {exc}")
                        continue
                    documented = set()
                    index = 0
                    while index < len(tokens):
                        token = tokens[index]
                        if token in {"&", "&&", "|", ";"}:
                            break
                        if token.startswith("-"):
                            option = token.split("=", 1)[0]
                            if option in flags:
                                documented.add(option)
                                if option in value_flags and "=" not in token:
                                    index += 1
                        index += 1
                    unsupported = sorted(documented - flags)
                    checked += 1
                    if unsupported:
                        errors.append(
                            f"{doc.relative_to(root)}:{line_number}: {reference} "
                            f"documents unsupported option(s): {', '.join(unsupported)}"
                        )
    return checked, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Check documented CLI flags against script --help output")
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root")
    args = parser.parse_args()
    root = args.root.resolve()
    checked, errors = verify(root)
    if errors:
        print("\n".join(f"FAIL: {error}" for error in errors), file=sys.stderr)
        print(f"Documentation verification failed with {len(errors)} error(s).", file=sys.stderr)
        return 1
    print(f"Validated {checked} documented script commands across {len(list(root.glob('*/SKILL.md')))} skills.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
