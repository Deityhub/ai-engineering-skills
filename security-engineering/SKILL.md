---
name: security-engineering
description: |
  Dedicated security engineer for architecture-level threat modeling, supply-chain integrity, secrets, CI/CD hardening, provenance, and incident response.

  **Trigger when user:** threat-models a system (STRIDE); reviews SBOM, provenance, SLSA, signing, or dependencies; manages secrets or secret rotation; hardens CI/CD pipelines; responds to a security incident; needs security architecture and release assurance.

  **Do NOT trigger for:** code-level SAST or ordinary implementation review (use staff-engineer), infrastructure provisioning (use platform-engineer), UI/accessibility review (use design-skill), product specifications (use product-engineering).

  Provides STRIDE modeling, supply-chain/provenance checks, secrets guidance, CI hardening, and incident-response references.
compatibility: "python3.10+, optional git"
---

# Security Engineering

Assess trust boundaries, supply-chain integrity, secrets, delivery pipelines, and incident response. Staff Engineer retains code-level SAST and secure coding patterns.

## Core workflow

1. Inventory components, identities, data flows, trust boundaries, and trust assumptions.
2. Model STRIDE threats and assign mitigations and residual risk.
3. Verify dependencies, SBOM, provenance, signatures, and reproducibility.
4. Check secret storage, rotation, exposure, and detection.
5. Audit CI/CD permissions, isolation, pinning, artifact handling, and approvals.
6. Define detection, containment, eradication, recovery, and evidence retention.

## References

- [STRIDE threat modeling](./references/threat-modeling-stride.md)
- [Supply-chain security](./references/supply-chain-security.md)
- [Secrets management](./references/secrets-management.md)
- [CI/CD hardening](./references/cicd-hardening.md)
- [Security incident response](./references/security-incident-response.md)
- [Lifecycle handoff contract](./references/handoff.md) — what the `security-assurance` phase produces
- Staff Engineer code-level security: [security-playbook.md](../staff-engineer/references/security-playbook.md)

## Scripts

- `scripts/stride-model.py`
- `scripts/check-supply-chain.py`
- `scripts/audit-cicd.py`
