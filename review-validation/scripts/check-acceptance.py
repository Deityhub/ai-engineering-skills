#!/usr/bin/env python3
"""Build an acceptance-criteria traceability matrix."""

import argparse
import json
import re
import subprocess
from pathlib import Path


def requirements(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    criteria = []
    for line in lines:
        value = re.sub(r"^\s*(?:[-*]\s*\[[ xX]\]\s*|[-*]\s*|\d+[.)]\s*)", "", line).strip()
        if value and len(value) >= 4:
            criteria.append(value)
    return criteria


def changed_paths(root, diff_text, files):
    paths = set(files or [])
    if diff_text:
        for line in diff_text.splitlines():
            match = re.match(r"[+-]{3} ([ab]/)?(.+)", line)
            if match and match.group(2) not in ("dev/null", "/dev/null"):
                paths.add(match.group(2))
    return sorted(paths)


def score(criterion, corpus):
    words = [word.lower() for word in re.findall(r"[A-Za-z][A-Za-z0-9_-]{3,}", criterion)]
    unique = set(words)
    if not unique:
        return "uncovered", []
    matches = [word for word in unique if word in corpus.lower()]
    ratio = len(matches) / len(unique)
    return ("covered" if ratio >= 0.6 else "partially-covered" if matches else "uncovered",
            sorted(matches))


def load_evidence(path):
    entries = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            entries.append(json.loads(line))
    return entries


def evidence_matches(criterion, entries):
    words = {word.lower() for word in re.findall(r"[A-Za-z][A-Za-z0-9_-]{4,}", criterion)}
    matched = []
    for entry in entries:
        text = " ".join(filter(None, [entry.get("artifact"), entry.get("summary")])).lower()
        hits = [word for word in words if word in text]
        if words and len(hits) / len(words) >= 0.6:
            matched.append(f"{entry.get('phase')}/{entry.get('artifact')}")
    return matched


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--requirements", required=True)
    parser.add_argument("--diff", default="")
    parser.add_argument("--files", nargs="*")
    parser.add_argument("--root", default=".")
    parser.add_argument("--evidence", help="Lifecycle evidence ledger (evidence.jsonl) to cross-reference")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()
    root = Path(args.root)
    diff_text = args.diff
    if args.diff and args.diff.startswith("@@"):
        diff_text = args.diff
    elif args.diff:
        candidate = Path(args.diff)
        if candidate.exists():
            diff_text = candidate.read_text(encoding="utf-8")
    criteria = requirements(args.requirements)
    paths = changed_paths(root, diff_text, args.files)
    corpus = diff_text + "\n" + "\n".join(path for path in paths)
    for path in paths:
        full = root / path
        if full.is_file():
            corpus += "\n" + full.read_text(encoding="utf-8", errors="replace")
    evidence_entries = load_evidence(args.evidence) if args.evidence else []
    matrix = []
    for criterion in criteria:
        status, matches = score(criterion, corpus)
        row = {"criterion": criterion, "status": status,
               "matched_terms": matches, "implementation_files": paths}
        if evidence_entries:
            row["evidence"] = evidence_matches(criterion, evidence_entries)
            if row["evidence"] and status != "uncovered":
                row["status"] = "verified"
        matrix.append(row)
    if args.format == "json":
        payload = matrix if not evidence_entries else {"matrix": matrix, "evidence_entries": len(evidence_entries)}
        print(json.dumps(payload, indent=2))
    else:
        print("# Acceptance Traceability Matrix")
        for row in matrix:
            print(f"- **{row['status']}** — {row['criterion']}")
            print("  - implementation/files: " + (", ".join(row["implementation_files"]) or "(none)"))
            if "evidence" in row:
                print("  - evidence: " + (", ".join(row["evidence"]) or "(none)"))
    return 1 if any(row["status"] in ("uncovered",) for row in matrix) else 0


if __name__ == "__main__":
    raise SystemExit(main())
