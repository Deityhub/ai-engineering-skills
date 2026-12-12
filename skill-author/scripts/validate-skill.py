#!/usr/bin/env python3
"""Check a skill package's required files, manifest, and eval schema keys.

Run with `--json` to assert against structured results from a local eval harness.
"""

import argparse
import json
import re
import sys
from pathlib import Path


REQUIRED_FILES = (
    "SKILL.md",
    "universal-prompt.md",
    "README.md",
    "PORTABILITY.md",
    "LICENSE.txt",
)
REQUIRED_DIRECTORIES = ("references", "scripts", "evals", "assets")
REQUIRED_EVAL_FIELDS = (
    "name",
    "description",
    "category",
    "priority",
    "input",
    "expected",
    "success_criteria",
)
MANIFEST_CHECKS = 6


def manifest_errors(root: Path) -> list[str]:
    """Return errors found in the package manifest frontmatter."""
    errors: list[str] = []
    manifest_path = root / "SKILL.md"
    if not manifest_path.is_file():
        return errors

    lines = manifest_path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return ["SKILL.md must start with YAML frontmatter"]
    try:
        end = next(index for index in range(1, len(lines)) if lines[index].strip() == "---")
    except StopIteration:
        return ["SKILL.md frontmatter is not closed"]

    frontmatter = "\n".join(lines[1:end])
    match = re.search(r"^name:\s*([a-z0-9]+(?:-[a-z0-9]+)*)\s*$", frontmatter, re.MULTILINE)
    if not match:
        errors.append("SKILL.md frontmatter needs a kebab-case name")
    elif match.group(1) != root.name:
        errors.append(
            f"manifest name {match.group(1)!r} does not match directory {root.name!r}"
        )
    if not re.search(r"^description:\s*\S", frontmatter, re.MULTILINE):
        errors.append("SKILL.md frontmatter needs a non-empty description")
    if not re.search(r"^compatibility:\s*\S", frontmatter, re.MULTILINE):
        errors.append("SKILL.md frontmatter needs compatibility")
    if "**Trigger when user:**" not in frontmatter:
        errors.append("manifest description needs a '**Trigger when user:**' boundary")
    if "**Do NOT trigger for:**" not in frontmatter:
        errors.append("manifest description needs a '**Do NOT trigger for:**' boundary")
    return errors


def eval_checks(root: Path) -> tuple[list[str], list[str], int]:
    """Return (errors, warnings, eval case count) for the package's eval files."""
    errors: list[str] = []
    warnings: list[str] = []
    eval_dir = root / "evals"
    if not eval_dir.is_dir():
        return errors, warnings, 0

    eval_files = sorted(eval_dir.glob("*.yaml"))
    for eval_path in eval_files:
        keys = {
            match.group(1)
            for line in eval_path.read_text(encoding="utf-8").splitlines()
            if (match := re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s|$)", line))
        }
        missing = [field for field in REQUIRED_EVAL_FIELDS if field not in keys]
        if missing:
            errors.append(f"{eval_path.name}: missing top-level eval fields: {', '.join(missing)}")
        if "harness" not in keys:
            warnings.append(f"{eval_path.name}: no harness declared; eval needs an AI client")
    return errors, warnings, len(eval_files)


def validate(root: Path) -> tuple[list[str], list[str], dict]:
    """Return (errors, warnings, summary) for the package at root."""
    errors: list[str] = []
    warnings: list[str] = []
    summary = {
        "total": 0,
        "errors": 0,
        "warnings": 0,
        "files": 0,
        "manifest_checks": MANIFEST_CHECKS,
        "evals": 0,
    }
    if not root.is_dir():
        errors.append(f"skill directory does not exist: {root}")
        summary["total"] = 1
        return errors, warnings, summary

    file_checks = 0
    for filename in REQUIRED_FILES:
        file_checks += 1
        if not (root / filename).is_file():
            errors.append(f"missing required file: {filename}")
    for dirname in REQUIRED_DIRECTORIES:
        file_checks += 1
        if not (root / dirname).is_dir():
            errors.append(f"missing required directory: {dirname}/")

    errors.extend(manifest_errors(root))
    eval_errors, eval_warnings, eval_count = eval_checks(root)
    errors.extend(eval_errors)
    warnings.extend(eval_warnings)
    if eval_count == 0:
        errors.append("evals/ must contain at least one .yaml case")

    summary.update(
        total=file_checks + MANIFEST_CHECKS + 1 + len(REQUIRED_EVAL_FIELDS) * eval_count,
        errors=len(errors),
        warnings=len(warnings),
        files=file_checks,
        evals=eval_count,
    )
    return errors, warnings, summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check the required structure and eval schema keys of a skill package."
    )
    parser.add_argument("skill_dir", type=Path, help="Path to the skill package directory")
    parser.add_argument("--json", action="store_true", help="Emit a structured JSON result on stdout")
    args = parser.parse_args()

    root = args.skill_dir
    errors, warnings, summary = validate(root)
    result = {
        "skill": root.name,
        "path": str(root),
        "status": "ok" if not errors else "error",
        "summary": summary,
        "errors": errors,
        "warnings": warnings,
    }

    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        for error in result["errors"]:
            print(f"error: {error}", file=sys.stderr)
        for warning in result["warnings"]:
            print(f"warning: {warning}", file=sys.stderr)
        if result["status"] == "ok":
            print(
                f"OK: {root} has required files and {summary['evals']} eval case(s)"
                f" ({summary['total']} checks, {summary['warnings']} warning(s))"
            )
        else:
            print(f"FAIL: {root} has {summary['errors']} error(s)", file=sys.stderr)

    if not root.is_dir():
        return 2
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())