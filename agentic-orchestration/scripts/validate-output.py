#!/usr/bin/env python3
"""Validate JSON agent output against a JSON Schema subset and JSON policy rules."""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read JSON from {path}: {exc}") from exc


def matches_type(value: Any, expected: str) -> bool:
    checks = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "null": lambda v: v is None,
    }
    return checks.get(expected, lambda _: False)(value)


def schema_errors(value: Any, schema: Dict[str, Any], path: str = "$") -> List[str]:
    errors: List[str] = []
    expected_type = schema.get("type")
    types = expected_type if isinstance(expected_type, list) else [expected_type]
    if expected_type and not any(matches_type(value, t) for t in types):
        return [f"{path}: expected {' or '.join(types)}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value is not in enum")
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: value does not equal const")
    if isinstance(value, dict):
        missing = [key for key in schema.get("required", []) if key not in value]
        errors.extend(f"{path}.{key}: required property is missing" for key in missing)
        properties = schema.get("properties", {})
        for key, child in properties.items():
            if key in value:
                errors.extend(schema_errors(value[key], child, f"{path}.{key}"))
        if schema.get("additionalProperties") is False:
            errors.extend(f"{path}.{key}: additional property is not allowed"
                          for key in value if key not in properties)
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: fewer than minItems")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: more than maxItems")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(value):
                errors.extend(schema_errors(item, item_schema, f"{path}[{index}]"))
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errors.append(f"{path}: shorter than minLength")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append(f"{path}: longer than maxLength")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            errors.append(f"{path}: does not match pattern")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: below minimum")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: above maximum")
    return errors


def value_at_path(data: Any, path: str) -> Any:
    current = data
    for part in path.split(".") if path else []:
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            raise KeyError(path)
    return current


def load_policies(path: Optional[Path]) -> List[Dict[str, Any]]:
    if path is None:
        return []
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    policies: List[Dict[str, Any]] = []
    for policy_file in files:
        document = read_json(policy_file)
        rules = document.get("rules", []) if isinstance(document, dict) else document
        if not isinstance(rules, list):
            raise ValueError(f"Policy {policy_file} must contain a 'rules' array")
        for rule in rules:
            if not isinstance(rule, dict) or not isinstance(rule.get("path"), str):
                raise ValueError(f"Every rule in {policy_file} needs a string 'path'")
            operators = {"exists", "equals", "not_equals", "minimum", "maximum", "in", "not_in"}
            unknown = set(rule) - (operators | {"path"})
            if unknown:
                raise ValueError(f"Unknown policy rule fields in {policy_file}: {', '.join(sorted(unknown))}")
            if not set(rule) & operators:
                raise ValueError(f"Policy rule in {policy_file} needs at least one constraint")
            if "exists" in rule and not isinstance(rule["exists"], bool):
                raise ValueError(f"Policy exists constraint in {policy_file} must be a boolean")
            policies.append(rule)
    return policies


def policy_errors(data: Any, rules: List[Dict[str, Any]]) -> List[str]:
    errors = []
    for rule in rules:
        path = rule["path"]
        try:
            actual = value_at_path(data, path)
            exists = True
        except KeyError:
            actual, exists = None, False
        label = f"policy {path}"
        if "exists" in rule and exists is not rule["exists"]:
            errors.append(f"{label}: expected exists={rule['exists']}")
        for key, comparator in (
            ("equals", lambda a, b: a == b),
            ("not_equals", lambda a, b: a != b),
            ("minimum", lambda a, b: isinstance(a, (int, float)) and not isinstance(a, bool) and a >= b),
            ("maximum", lambda a, b: isinstance(a, (int, float)) and not isinstance(a, bool) and a <= b),
            ("in", lambda a, b: a in b),
            ("not_in", lambda a, b: a not in b),
        ):
            if key in rule and (not exists or not comparator(actual, rule[key])):
                errors.append(f"{label}: failed {key} rule")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate JSON output against schema and policy rules")
    parser.add_argument("--output", required=True, type=Path, help="Agent output JSON file")
    parser.add_argument("--schema", required=True, type=Path, help="JSON Schema file")
    parser.add_argument("--policies", type=Path, help="JSON policy file or directory of JSON policy files")
    parser.add_argument("--report", type=Path, help="Write validation report to a file")
    args = parser.parse_args()
    try:
        data, schema = read_json(args.output), read_json(args.schema)
        if not isinstance(schema, dict):
            raise ValueError("JSON Schema root must be an object")
        errors = schema_errors(data, schema)
        errors.extend(policy_errors(data, load_policies(args.policies)))
        result = {"valid": not errors, "errors": errors}
        rendered = json.dumps(result, indent=2)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(rendered + "\n", encoding="utf-8")
        print(rendered)
        return 0 if result["valid"] else 1
    except (OSError, ValueError, TypeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
