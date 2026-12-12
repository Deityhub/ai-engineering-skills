#!/usr/bin/env python3
"""Turn a component CSV table into a STRIDE threat matrix."""

import argparse
import csv
import json

CATEGORIES = {
    "S": ("Spoofing", "Strong authentication, mutual TLS, signed requests"),
    "T": ("Tampering", "Signatures, integrity checks, immutable audit logs"),
    "R": ("Repudiation", "Tamper-evident audit trail and non-repudiation"),
    "I": ("Information Disclosure", "Encryption, least privilege, classification"),
    "D": ("Denial of Service", "Rate limits, quotas, autoscaling, circuit breakers"),
    "E": ("Elevation of Privilege", "RBAC/ABAC, deny-by-default, isolation"),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()
    rows = []
    with open(args.input, newline="", encoding="utf-8") as handle:
        for component in csv.DictReader(handle):
            categories = component.get("stride", "STRIDE").upper()
            for key, (name, mitigation) in CATEGORIES.items():
                if key in categories or "STRIDE" in categories:
                    rows.append({"component": component.get("component", ""),
                                 "boundary": component.get("boundary", ""),
                                 "category": name,
                                 "threat": component.get("threat", ""),
                                 "mitigation": component.get("mitigation", mitigation)})
    if args.format == "json":
        print(json.dumps(rows, indent=2))
    else:
        print("# STRIDE Threat Model")
        for row in rows:
            print(f"- **{row['category']}** — {row['component']} ({row['boundary']})")
            print(f"  - Threat: {row['threat'] or 'Define component-specific threat'}")
            print(f"  - Mitigation: {row['mitigation']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
