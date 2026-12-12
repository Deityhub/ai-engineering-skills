#!/usr/bin/env python3
"""Calculate retrieval precision and recall from JSONL judgments."""

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--queries", required=True)
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()
    rows = [json.loads(line) for line in Path(args.queries).read_text(encoding="utf-8").splitlines() if line.strip()]
    precisions = []
    recalls = []
    per_query = []
    for row in rows:
        retrieved = set(row.get("retrieved", [])[:args.k])
        relevant = set(row.get("relevant", []))
        hit = retrieved & relevant
        precision = len(hit) / len(retrieved) if retrieved else 0
        recall = len(hit) / len(relevant) if relevant else 0
        precisions.append(precision)
        recalls.append(recall)
        per_query.append({"query": row.get("id", row.get("query", "")),
                          "precision_at_k": precision, "recall": recall,
                          "retrieved": len(retrieved), "relevant": len(relevant)})
    report = {"k": args.k,
              "mean_precision_at_k": sum(precisions) / len(precisions) if precisions else 0,
              "mean_recall": sum(recalls) / len(recalls) if recalls else 0,
              "queries": per_query}
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print("# Retrieval Evaluation")
        print(f"- Mean precision@{args.k}: {report['mean_precision_at_k']:.3f}")
        print(f"- Mean recall: {report['mean_recall']:.3f}")
        for row in per_query:
            print(f"- {row['query']}: precision={row['precision_at_k']:.3f}, recall={row['recall']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
