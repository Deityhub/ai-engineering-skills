#!/usr/bin/env python3
"""Estimate token cost and provide a total and per-success cost."""

import argparse
import json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-tokens", type=int, required=True)
    parser.add_argument("--output-tokens", type=int, required=True)
    parser.add_argument("--input-price", type=float, required=True, help="USD per 1 million input tokens")
    parser.add_argument("--output-price", type=float, required=True, help="USD per 1 million output tokens")
    parser.add_argument("--successful-tasks", type=int, default=1)
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()
    input_cost = args.input_tokens * args.input_price / 1_000_000
    output_cost = args.output_tokens * args.output_price / 1_000_000
    total = input_cost + output_cost
    report = {"input_cost_usd": input_cost, "output_cost_usd": output_cost,
              "total_usd": total,
              "cost_per_successful_task_usd": total / args.successful_tasks if args.successful_tasks else None}
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print("# LLM Cost Estimate")
        print(f"- Input: ${input_cost:.6f}")
        print(f"- Output: ${output_cost:.6f}")
        print(f"- Total: ${total:.6f}")
        print(f"- Per successful task: ${report['cost_per_successful_task_usd']:.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
