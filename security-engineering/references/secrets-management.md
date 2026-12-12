# Secrets Management

Store secrets in a managed vault or secret service, scope by workload, avoid repository and build-log exposure, rotate regularly, and revoke compromised values immediately.

## Exposure workflow

1. Revoke compromised credentials.
2. Rotate in the vault and dependent workloads.
3. Audit access logs and downstream misuse.
4. Update CI/CD secret bindings.
5. Document containment and recovery evidence.

Detect private keys, cloud credentials, generic high-entropy secret assignments, and CI environment leakage. Never treat a pattern match as confirmed compromise without context.
