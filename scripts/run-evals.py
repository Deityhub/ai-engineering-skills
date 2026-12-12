#!/usr/bin/env python3
"""Validate eval definitions and execute only their declared local harness checks."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple


ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FIELDS = {"name", "description", "category", "priority", "input", "expected", "success_criteria"}
ASSERTION_KEYS = {"path", "equals", "min", "max", "min_items", "max_items", "contains", "not_contains"}
HARNESS_KEYS = {"script", "command", "setup", "assertions", "exit_codes", "steps", "timeout"}
STEP_KEYS = {"name", "script", "command", "assertions", "exit_codes", "timeout"}


def yaml_module():
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("PyYAML is required to parse eval YAML (install with: python3 -m pip install pyyaml)") from exc
    return yaml


def validate_assertions(assertions: Any, label: str) -> List[str]:
    errors = []
    if not isinstance(assertions, list) or not assertions:
        return [f"{label}: assertions must be a non-empty list"]
    for index, assertion in enumerate(assertions, 1):
        prefix = f"{label}: assertion {index}"
        if not isinstance(assertion, dict):
            errors.append(f"{prefix} must be a mapping")
            continue
        missing = {"path"} - set(assertion)
        extra = set(assertion) - ASSERTION_KEYS
        if missing:
            errors.append(f"{prefix} is missing path")
        if extra:
            errors.append(f"{prefix} has unsupported keys: {', '.join(sorted(extra))}")
        if not isinstance(assertion.get("path"), str):
            errors.append(f"{prefix} path must be a string")
        if not set(assertion).intersection(ASSERTION_KEYS - {"path"}):
            errors.append(f"{prefix} must include an assertion operator")
        for operator in ("min", "max"):
            if operator in assertion and (
                not isinstance(assertion[operator], (int, float))
                or isinstance(assertion[operator], bool)
            ):
                errors.append(f"{prefix} {operator} must be numeric")
        for operator in ("min_items", "max_items"):
            if operator in assertion and (
                not isinstance(assertion[operator], int)
                or isinstance(assertion[operator], bool)
                or assertion[operator] < 0
            ):
                errors.append(f"{prefix} {operator} must be a non-negative integer")
    return errors


def validate_step(step: Any, label: str) -> List[str]:
    if not isinstance(step, dict):
        return [f"{label}: harness step must be a mapping"]
    errors = []
    extra = set(step) - STEP_KEYS
    if extra:
        errors.append(f"{label}: unsupported step keys: {', '.join(sorted(extra))}")
    if not isinstance(step.get("script"), str) or not step["script"].strip():
        errors.append(f"{label}: script must be a non-empty path")
    command = step.get("command")
    if not isinstance(command, list) or not command or not all(isinstance(item, str) for item in command):
        errors.append(f"{label}: command must be a non-empty list of strings")
    errors.extend(validate_assertions(step.get("assertions"), label))
    exit_codes = step.get("exit_codes", [0])
    if not isinstance(exit_codes, list) or not exit_codes or not all(
        isinstance(code, int) and not isinstance(code, bool) for code in exit_codes
    ):
        errors.append(f"{label}: exit_codes must be a non-empty list of integers")
    timeout = step.get("timeout", 120)
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or timeout <= 0:
        errors.append(f"{label}: timeout must be a positive number")
    return errors


def validate_harness(harness: Any, label: str) -> List[str]:
    if not isinstance(harness, dict):
        return [f"{label}: harness must be a mapping"]
    errors = []
    extra = set(harness) - HARNESS_KEYS
    if extra:
        errors.append(f"{label}: unsupported harness keys: {', '.join(sorted(extra))}")
    setup = harness.get("setup", {})
    if not isinstance(setup, dict) or not all(
        isinstance(path, str) and isinstance(contents, str) for path, contents in setup.items()
    ):
        errors.append(f"{label}: setup must map relative file paths to string contents")
    if "steps" in harness:
        if "script" in harness or "command" in harness or "assertions" in harness:
            errors.append(f"{label}: use either steps or a single script/command, not both")
        steps = harness["steps"]
        if not isinstance(steps, list) or not steps:
            errors.append(f"{label}: steps must be a non-empty list")
        else:
            for index, step in enumerate(steps, 1):
                errors.extend(validate_step(step, f"{label}: step {index}"))
    else:
        errors.extend(validate_step(
            {key: value for key, value in harness.items() if key != "setup"},
            label,
        ))
    return errors


def validate_eval(document: Any, path: Path, root: Path) -> List[str]:
    label = str(path.relative_to(root))
    if not isinstance(document, dict):
        return [f"{label}: eval must be a YAML mapping"]
    errors = []
    missing = REQUIRED_FIELDS - set(document)
    extra = set(document) - REQUIRED_FIELDS - {"harness"}
    if missing:
        errors.append(f"{label}: missing fields: {', '.join(sorted(missing))}")
    if extra:
        errors.append(f"{label}: unsupported fields: {', '.join(sorted(extra))}")
    for field in ("name", "description", "category", "priority"):
        if not isinstance(document.get(field), str) or not document[field].strip():
            errors.append(f"{label}: {field} must be a non-empty string")
    for field in ("input", "expected"):
        if not isinstance(document.get(field), (dict, list, str)):
            errors.append(f"{label}: {field} must be an object, array, or string")
    criteria = document.get("success_criteria")
    if not isinstance(criteria, list) or not criteria:
        errors.append(f"{label}: success_criteria must be a non-empty list")
    if "harness" in document:
        errors.extend(validate_harness(document["harness"], f"{label}: harness"))
    return errors


def resolve_script(reference: str, root: Path) -> Path:
    candidate = (root / reference).resolve()
    if not candidate.is_relative_to(root.resolve()) or not candidate.is_file():
        raise FileNotFoundError(f"script must be a file within the repository: {reference}")
    return candidate


def safe_setup_path(relative_path: str, temp_root: Path) -> Path:
    relative = Path(relative_path)
    destination = (temp_root / relative).resolve()
    if relative.is_absolute() or not destination.is_relative_to(temp_root.resolve()):
        raise ValueError(f"setup path must stay inside the temporary directory: {relative_path}")
    return destination


def materialize_setup(document: Dict[str, Any], harness: Dict[str, Any], temp_root: Path) -> None:
    files = dict(harness.get("setup", {}))
    input_data = document.get("input", {})
    code_samples = input_data.get("code_samples", []) if isinstance(input_data, dict) else []
    if code_samples:
        if not isinstance(code_samples, list):
            raise ValueError("input.code_samples must be a list")
        for sample in code_samples:
            if not isinstance(sample, dict) or not isinstance(sample.get("file"), str) or not isinstance(sample.get("content"), str):
                raise ValueError("each input.code_samples entry must contain string file and content fields")
            if sample["file"] in files:
                raise ValueError(f"duplicate setup path: {sample['file']}")
            files[sample["file"]] = sample["content"]

    for relative_path, contents in files.items():
        destination = safe_setup_path(relative_path, temp_root)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(contents, encoding="utf-8")


def json_path(value: Any, path: str) -> Any:
    if path in ("", "$"):
        return value
    path = path[2:] if path.startswith("$.") else path
    current = value
    for component in path.split("."):
        if isinstance(current, dict) and component in current:
            current = current[component]
        else:
            raise KeyError(f"JSON path {path!r} could not resolve component {component!r}")
    return current


def contains_value(actual: Any, expected: Any) -> bool:
    if isinstance(actual, list):
        return any(contains_value(item, expected) for item in actual)
    if isinstance(actual, dict) and isinstance(expected, dict):
        return all(key in actual and contains_value(actual[key], value) for key, value in expected.items())
    if isinstance(actual, str) and isinstance(expected, str):
        return expected in actual
    return actual == expected


def evaluate_assertions(output: Any, assertions: List[Dict[str, Any]]) -> Tuple[List[str], List[Dict[str, Any]]]:
    failures = []
    observed: List[Dict[str, Any]] = []
    for index, assertion in enumerate(assertions, 1):
        path = assertion["path"]
        try:
            actual = json_path(output, path)
        except KeyError as exc:
            failures.append(f"assertion {index}: {exc}")
            continue
        for operator in ASSERTION_KEYS - {"path"}:
            if operator not in assertion:
                continue
            expected = assertion[operator]
            passed = True
            if operator == "equals":
                passed = actual == expected
            elif operator == "min":
                passed = isinstance(actual, (int, float)) and actual >= expected
            elif operator == "max":
                passed = isinstance(actual, (int, float)) and actual <= expected
            elif operator == "min_items":
                passed = isinstance(actual, (list, dict, str)) and len(actual) >= expected
            elif operator == "max_items":
                passed = isinstance(actual, (list, dict, str)) and len(actual) <= expected
            elif operator == "contains":
                expectations = expected if isinstance(expected, list) else [expected]
                passed = all(contains_value(actual, item) for item in expectations)
            elif operator == "not_contains":
                expectations = expected if isinstance(expected, list) else [expected]
                passed = all(not contains_value(actual, item) for item in expectations)
            observation = actual
            if isinstance(actual, list):
                if operator in ("min_items", "max_items"):
                    observation = {"items": len(actual)}
                elif operator in ("contains", "not_contains"):
                    expectations = expected if isinstance(expected, list) else [expected]
                    matches = [
                        item
                        for item in actual
                        if any(contains_value(item, expected_item) for expected_item in expectations)
                    ]
                    observation = {"items": len(actual), "matches": matches}
            observed.append({
                "path": path or "$",
                "operator": operator,
                "passed": passed,
                "expected": expected,
                "observed": observation,
            })
            if not passed:
                failures.append(
                    f"assertion {index}: {path or '$'} {operator} {json.dumps(expected, sort_keys=True)} "
                    f"failed; observed {json.dumps(actual, sort_keys=True, default=str)}"
                )
    return failures, observed


def run_step(step: Dict[str, Any], temp_root: Path, root: Path, label: str) -> Dict[str, Any]:
    name = step.get("name", label)
    result: Dict[str, Any] = {
        "name": name,
        "script": step["script"],
        "passed": False,
        "skipped": False,
        "failures": [],
        "observed": [],
    }
    try:
        script = resolve_script(step["script"], root)
        command = [item.replace("{temp_dir}", str(temp_root)) for item in step["command"]]
        completed = subprocess.run(
            [sys.executable, str(script), *command],
            cwd=temp_root,
            capture_output=True,
            text=True,
            timeout=step.get("timeout", 120),
            check=False,
        )
        result["returncode"] = completed.returncode
        exit_codes = step.get("exit_codes", [0])
        if completed.returncode not in exit_codes:
            result["failures"].append(
                f"exit code {completed.returncode} not in expected exit_codes {exit_codes}"
            )
        try:
            parsed = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            result["failures"].append(f"stdout is not valid JSON: {exc}")
            result["stdout"] = completed.stdout[:1000]
            result["stderr"] = completed.stderr[:1000]
        else:
            failures, observed = evaluate_assertions(parsed, step["assertions"])
            result["failures"].extend(failures)
            result["observed"] = observed
            result["skipped"] = isinstance(parsed, dict) and parsed.get("status") == "skipped"
        if completed.stderr.strip():
            result["stderr"] = completed.stderr.strip()[:1000]
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        result["failures"].append(f"{type(exc).__name__}: {exc}")
    result["passed"] = not result["failures"] and not result["skipped"]
    return result


def run_harness(document: Dict[str, Any], root: Path) -> List[Dict[str, Any]]:
    harness = document["harness"]
    steps = harness.get("steps", [harness])
    results = []
    with tempfile.TemporaryDirectory(prefix="skill-eval-") as directory:
        temp_root = Path(directory).resolve()
        materialize_setup(document, harness, temp_root)
        for index, step in enumerate(steps, 1):
            results.append(run_step(step, temp_root, root, f"step-{index}"))
    return results


def classify_and_run(path: Path, document: Dict[str, Any], root: Path) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "file": str(path.relative_to(root)),
        "name": document["name"],
    }
    if "harness" not in document:
        result.update(
            status="model-dependent (needs an AI client)",
            note="No harness is declared; this eval was not executed.",
        )
        return result
    steps = run_harness(document, root)
    if any(step["failures"] for step in steps):
        status = "FAIL"
    elif any(step["skipped"] for step in steps):
        status = "SKIP"
    else:
        status = "PASS"
    result.update(
        status=status,
        scope="Declared harness checks only; model-dependent evaluation criteria were not run.",
        steps=steps,
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate eval YAML and run declared script harnesses")
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()
    try:
        yaml = yaml_module()
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    root = args.root.resolve()
    results = []
    try:
        paths = sorted(root.glob("*/evals/*.yaml"))
        for path in paths:
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
            errors = validate_eval(document, path, root)
            if errors:
                raise ValueError("\n".join(errors))
            results.append(classify_and_run(path, document, root))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    harnessed = [result for result in results if "steps" in result]
    passed = sum(result["status"] == "PASS" for result in harnessed)
    failed = sum(result["status"] == "FAIL" for result in harnessed)
    skipped = sum(result["status"] == "SKIP" for result in harnessed)
    model_dependent = sum(result["status"].startswith("model-dependent") for result in results)
    if args.format == "json":
        print(json.dumps({
            "count": len(results),
            "harnessed": len(harnessed),
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "model_dependent_not_run": model_dependent,
            "evals": results,
        }, indent=2, default=str))
    else:
        print(f"Validated {len(results)} eval definitions:")
        for result in results:
            if "steps" not in result:
                print(f"- {result['file']}: {result['status']}")
                print(f"  {result['note']}")
                continue
            suffix = " (harness checks only)" if result["status"] != "SKIP" else " (optional dependency unavailable)"
            print(f"- {result['file']}: {result['status']}{suffix}")
            for step in result["steps"]:
                status = "FAIL" if step["failures"] else ("SKIP" if step["skipped"] else "PASS")
                print(f"  - {step['name']}: {status}; exit={step.get('returncode', 'not run')}")
                if step["observed"]:
                    print(f"    observed: {json.dumps(step['observed'], sort_keys=True, default=str)}")
                if step.get("stdout"):
                    print(f"    stdout: {step['stdout']!r}")
                if step.get("stderr"):
                    print(f"    stderr: {step['stderr']!r}")
                for failure in step["failures"]:
                    print(f"    failure: {failure}")
        print(f"Harness checks: {passed} passed, {failed} failed, {skipped} skipped.")
        print(f"Model-dependent evals not run: {model_dependent}.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
