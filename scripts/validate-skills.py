#!/usr/bin/env python3
"""Validate skill manifests, required files, and evaluation YAML schemas."""

import argparse
import sys
from pathlib import Path
from typing import Any, List


ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FILES = ("SKILL.md", "README.md", "PORTABILITY.md", "universal-prompt.md", "LICENSE.txt")
REQUIRED_DIRECTORIES = ("references", "scripts")
EVAL_FIELDS = {"name", "description", "category", "priority", "input", "expected", "success_criteria"}
OPTIONAL_EVAL_FIELDS = {"harness"}


def yaml_module():
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("PyYAML is required to parse skill YAML files (install with: python3 -m pip install pyyaml)") from exc
    return yaml


def frontmatter(path: Path, yaml: Any) -> Any:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path.relative_to(ROOT)}: missing YAML frontmatter")
    end = text.find("\n---", 4)
    if end < 0:
        raise ValueError(f"{path.relative_to(ROOT)}: unterminated YAML frontmatter")
    return yaml.safe_load(text[4:end])


def validate(root: Path) -> List[str]:
    yaml = yaml_module()
    errors: List[str] = []
    skill_dirs = sorted(path.parent for path in root.glob("*/SKILL.md"))
    if not skill_dirs:
        return ["No skill directories containing SKILL.md were found"]

    for skill_dir in skill_dirs:
        for filename in REQUIRED_FILES:
            if not (skill_dir / filename).is_file():
                errors.append(f"{skill_dir.name}: missing required file {filename}")
        for dirname in REQUIRED_DIRECTORIES:
            if not (skill_dir / dirname).is_dir():
                errors.append(f"{skill_dir.name}: missing required directory {dirname}/")
        manifest_path = skill_dir / "SKILL.md"
        try:
            manifest = frontmatter(manifest_path, yaml)
            if not isinstance(manifest, dict):
                errors.append(f"{skill_dir.name}/SKILL.md: frontmatter must be a YAML mapping")
                continue
            if manifest.get("name") != skill_dir.name:
                errors.append(
                    f"{skill_dir.name}/SKILL.md: name must equal parent directory "
                    f"({skill_dir.name!r}), got {manifest.get('name')!r}"
                )
            description = manifest.get("description")
            if not isinstance(description, str) or not description.strip():
                errors.append(f"{skill_dir.name}/SKILL.md: description must be a non-empty string")
        except (OSError, ValueError, yaml.YAMLError) as exc:
            errors.append(f"{skill_dir.name}/SKILL.md: {exc}")

        for eval_path in sorted((skill_dir / "evals").glob("*.yaml")):
            try:
                document = yaml.safe_load(eval_path.read_text(encoding="utf-8"))
                label = eval_path.relative_to(root)
                if not isinstance(document, dict):
                    errors.append(f"{label}: eval must be a YAML mapping")
                    continue
                missing = sorted(EVAL_FIELDS - set(document))
                extra = sorted(set(document) - EVAL_FIELDS - OPTIONAL_EVAL_FIELDS)
                if missing:
                    errors.append(f"{label}: missing fields: {', '.join(missing)}")
                if extra:
                    errors.append(f"{label}: unsupported fields: {', '.join(extra)}")
                for field in ("name", "description", "category", "priority"):
                    if not isinstance(document.get(field), str) or not document[field].strip():
                        errors.append(f"{label}: {field} must be a non-empty string")
                if not isinstance(document.get("input"), (dict, list, str)):
                    errors.append(f"{label}: input must be an object, array, or string")
                if not isinstance(document.get("expected"), (dict, list, str)):
                    errors.append(f"{label}: expected must be an object, array, or string")
                criteria = document.get("success_criteria")
                if not isinstance(criteria, list) or not criteria:
                    errors.append(f"{label}: success_criteria must be a non-empty list")
                if "harness" in document:
                    harness = document["harness"]
                    if not isinstance(harness, dict):
                        errors.append(f"{label}: harness must be a mapping")
                    else:
                        if "setup" in harness and (
                            not isinstance(harness["setup"], dict)
                            or not all(
                                isinstance(path, str) and isinstance(contents, str)
                                for path, contents in harness["setup"].items()
                            )
                        ):
                            errors.append(f"{label}: harness.setup must map file paths to string contents")
                        steps = harness.get("steps", [harness])
                        if not isinstance(steps, list) or not steps:
                            errors.append(f"{label}: harness.steps must be a non-empty list")
                        else:
                            for index, step in enumerate(steps, 1):
                                step_label = f"{label}: harness step {index}"
                                if not isinstance(step, dict):
                                    errors.append(f"{step_label} must be a mapping")
                                    continue
                                if not isinstance(step.get("script"), str) or not step["script"].strip():
                                    errors.append(f"{step_label} requires a script path")
                                command = step.get("command")
                                if not isinstance(command, list) or not all(
                                    isinstance(item, str) for item in command
                                ):
                                    errors.append(f"{step_label} command must be a list of strings")
                                assertions = step.get("assertions")
                                if not isinstance(assertions, list) or not assertions:
                                    errors.append(f"{step_label} assertions must be a non-empty list")
                                elif any(
                                    not isinstance(assertion, dict)
                                    or not isinstance(assertion.get("path"), str)
                                    or not set(assertion).intersection(
                                        {"equals", "min", "max", "min_items", "max_items", "contains", "not_contains"}
                                    )
                                    for assertion in assertions
                                ):
                                    errors.append(f"{step_label} has an invalid assertion")
            except (OSError, yaml.YAMLError) as exc:
                errors.append(f"{eval_path.relative_to(root)}: invalid YAML: {exc}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate skill structure, manifests, and eval schemas")
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root (default: script parent)")
    args = parser.parse_args()
    try:
        errors = validate(args.root.resolve())
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("\n".join(f"FAIL: {error}" for error in errors), file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1
    skill_count = len(list(args.root.glob("*/SKILL.md")))
    eval_count = len(list(args.root.glob("*/evals/*.yaml")))
    print(f"Validated {skill_count} skills and {eval_count} eval YAML files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
