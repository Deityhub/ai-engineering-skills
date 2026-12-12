# Supply-Chain Security

## Provenance and artifacts

- Generate a machine-readable SBOM for build and deployed artifacts.
- Verify signatures and provenance before promotion.
- Prefer SLSA Level 3+ for high-integrity release pipelines.
- Reproduce builds where feasible and detect source/dependency substitution.

## Dependencies

Pin dependencies, prefer lockfiles and digest-pinned images/actions, scan for known vulnerabilities and license violations, and define update SLAs:

| Severity | Target |
|---|---|
| Critical | Emergency patch within 24 hours |
| High | Patch within 7 days |
| Medium | Patch within 30 days |
| Low | Batch within 90 days |

Record missing SBOM, provenance, signature, or reproducibility as evidence gaps.
