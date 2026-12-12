# CI/CD Hardening

## Pipeline controls

- Pin third-party actions and dependencies to trusted commit digests.
- Enforce least-privilege, short-lived, environment-scoped credentials.
- Separate build, signing, approval, and production deployment identities.
- Disable untrusted pull-request write tokens and secret access.
- Isolate runners, pin versions, and use ephemeral environments.
- Verify artifact signatures and provenance before deployment.
- Require protected branches, reviewed changes, and auditable approvals.

Record missing controls as findings rather than assuming their presence.
