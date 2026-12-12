#!/usr/bin/env python3
"""Compare prompt or model results against a baseline."""

import argparse
import json
from pathlib import Path


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data if isinstance(data, list) else data.get("results", [])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", required=True)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()
    results = load(args.results)
    baseline = load(args.baseline)
    base_passes = sum(bool(row.get("pass", row.get("passed", False))) for row in baseline)
    result_passes = sum(bool(row.get("pass", row.get("passed", False))) for row in results)
    base_rate = base_passes / len(baseline) if baseline else 0
    result_rate = result_passes / len(results) if results else 0
    report = {"baseline_pass_rate": base_rate, "result_pass_rate": result_rate,
              "delta": result_rate - base_rate, "baseline_cases": len(baseline),
              "result_cases": len(results)}
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print("# Prompt Regression Report")
        print(f"- Baseline: {base_passes}/{len(baseline)} ({base_rate:.3f})")
        print(f"- Results: {result_passes}/{len(results)} ({result_rate:.3f})")
        print(f"- Delta: {report['delta']:+.3f}")
    return 0 if result_rate >= base_rate else 1


if __name__ == "__main__":
    raise SystemExit(main())
