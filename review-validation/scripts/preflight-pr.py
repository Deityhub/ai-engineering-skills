#!/usr/bin/env python3
"""Pre-PR gate: test/lint commands, diff size, markers, and release note draft."""

import argparse
import json
import re
import subprocess
from pathlib import Path


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)


def count_diff(root):
    result = git(root, "diff", "--stat")
    return result.stdout.strip() or "(no working-tree diff)"


def tests_and_lints(root):
    checks = []
    package = root / "package.json"
    if package.exists():
        import json as jsonlib
        data = jsonlib.loads(package.read_text(encoding="utf-8"))
        scripts = data.get("scripts", {})
        for name in ("test", "lint", "typecheck", "build"):
            if name in scripts:
                checks.append((name, "npm run " + name))
    makefile = root / "Makefile"
    if makefile.exists():
        text = makefile.read_text(encoding="utf-8")
        for name in ("test", "lint", "typecheck", "build"):
            if re.match(r"^" + name + r":", text, re.M):
                checks.append((name, "make " + name))
    pyproject = root / "pyproject.toml"
    if pyproject.exists():
        text = pyproject.read_text(encoding="utf-8")
        if "[tool.pytest" in text:
            checks.append(("test", "python3 -m pytest"))
    return checks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    results = []
    failed = False
    for name, command in tests_and_lints(root):
        try:
            result = subprocess.run(command, cwd=root, shell=True, capture_output=True, text=True, timeout=300)
            output = (result.stdout + result.stderr).strip()
            results.append({"name": name, "command": command, "exit_code": result.returncode,
                            "output": "\n".join(output.splitlines()[-20:])})
            if result.returncode:
                failed = True
        except Exception as exc:
            results.append({"name": name, "command": command, "exit_code": "error", "output": str(exc)})
            failed = True
    diff_stat = count_diff(root)
    marker_hits = []
    for path in root.rglob("*"):
        if not path.is_file() or ".git" in path.parts:
            continue
        if path.name == ".gitignore":
            continue
        try:
            for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if re.search(r"\b(?:TODO|FIXME|TEMP)\b", line, re.I):
                    if "TODO/FIXME comments" in line:
                        continue
                    if "TODO/FIXME/TEMP" in line and "print(" in line:
                        continue
                    if path.suffix == ".py" and re.search(r'r["\'].*(?:TODO|FIXME|TEMP)', line, re.I):
                        continue
                    marker_hits.append({"file": str(path.relative_to(root)), "line": number, "text": line.strip()})
        except OSError:
            pass
    if marker_hits:
        failed = True
    changed = git(root, "diff", "--name-only").stdout.splitlines()
    release_notes = "Changes: " + ", ".join(changed[:20]) if changed else "No working-tree changes detected."
    report = {"verdict": "no-go" if failed else "go", "checks": results,
              "diff": diff_stat, "markers": marker_hits, "release_notes": release_notes}
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print("# Pre-PR Report")
        print(f"\n**Verdict: {report['verdict']}**")
        print("\n## Checks")
        for item in results:
            print(f"- {item['name']}: `{item['command']}` exit {item['exit_code']}")
        print("\n## Diff")
        print(diff_stat)
        print("\n## TODO/FIXME/TEMP")
        if marker_hits:
            for hit in marker_hits:
                print(f"- `{hit['file']}:{hit['line']}` {hit['text']}")
        else:
            print("- None found")
        print("\n## Release notes draft")
        print(release_notes)
    return 1 if failed else 0


if __name__ == "__main__":
    import re
    raise SystemExit(main())
