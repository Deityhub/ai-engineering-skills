#!/usr/bin/env python3
"""Check SBOM, provenance, signature, and SLSA evidence files."""

import argparse
import json
from pathlib import Path


def present(path):
    return bool(path and Path(path).is_file())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sbom")
    parser.add_argument("--provenance")
    parser.add_argument("--signature")
    parser.add_argument("--slsa")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()
    evidence = {
        "sbom": present(args.sbom),
        "provenance": present(args.provenance),
        "signature": present(args.signature),
        "slsa": present(args.slsa),
    }
    findings = [{"control": name, "status": "present" if value else "missing"} for name, value in evidence.items()]
    report = {"evidence": evidence, "findings": findings,
              "gap_count": sum(not value for value in evidence.values())}
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print("# Supply-Chain Evidence Report")
        for finding in findings:
            print(f"- **{finding['control']}**: {finding['status']}")
    return 1 if report["gap_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
