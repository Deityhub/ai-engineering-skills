# Security Engineering Skill

Architecture-level security for STRIDE, supply-chain integrity, secrets, CI/CD hardening, and incident response.

```bash
load_skill("security-engineering")
python3 scripts/stride-model.py --help
python3 scripts/check-supply-chain.py --help
python3 scripts/audit-cicd.py --help
```

## Scripts

```bash
python3 scripts/stride-model.py --input components.csv --format markdown
python3 scripts/check-supply-chain.py --sbom sbom.json --provenance provenance.json --format json
python3 scripts/audit-cicd.py --path .github/workflows --format markdown
```
