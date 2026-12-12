# Threat Modeling with STRIDE

Model assets, actors, components, data flows, trust boundaries, and data classifications. Apply one category per flow or component:

| Category | Question | Example mitigation |
|---|---|---|
| Spoofing | Can an identity be impersonated? | Strong authentication, mutual TLS, signed requests |
| Tampering | Can data or configuration be modified? | Signatures, integrity checks, immutable audit logs |
| Repudiation | Can actions be denied? | Tamper-evident audit trails and non-repudiation |
| Information disclosure | Can sensitive data escape? | Encryption, least privilege, data classification |
| Denial of service | Can availability be exhausted? | Rate limits, quotas, autoscaling, circuit breakers |
| Elevation of privilege | Can authority increase improperly? | RBAC/ABAC, deny-by-default, privilege separation |

Draw boundaries explicitly and record attacker capability, impact, existing control, residual risk, owner, and validation.
