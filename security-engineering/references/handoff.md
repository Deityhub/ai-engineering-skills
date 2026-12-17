# Security Handoff — Conditional Phase Contract

Defines what `security-engineering` produces for the `security-assurance` phase of the delivery
lifecycle, so other skills can consume it without reading the full playbook.

## When the phase activates

The root orchestrator selects the `security` capability when the change involves: authentication
or authorization logic, sessions/tokens/keys, personal or sensitive data, payment or PII flows,
file uploads, public network exposure, new dependencies with elevated risk, or trust-boundary
changes (new service, new tenant, new integration).

## Required artifact: `threat-model.md`

Minimum content (scaled to risk — a typo fix in a copy string does not need a full STRIDE pass):

1. **Scope & trust boundaries**: components, identities, data flows added or changed.
2. **STRIDE findings** (see `threat-modeling-stride.md`): threat, mitigation, residual risk.
3. **Secrets check**: no new secrets in code/config/logs; storage and rotation path stated
   (`secrets-management.md`).
4. **Supply-chain delta**: new/updated dependencies, pinned versions, license implications
   (`supply-chain-security.md`).
5. **Findings list** in the shared vocabulary: severity (`critical`/`major`/`minor`), `file:line`
   where applicable, fix, and disposition.

## Handoff rules

- Zero unresolved `critical` findings is required for the `review` verdict to be `pass`; `major`
  findings must be dispositioned (fixed, accepted with owner, or deferred with ticket) — the
  verdict may then be `pass-with-caveats`.
- Findings feed the `build` phase as constraints and the `verify` phase as required checks
  (e.g. "add test for the injection vector").
- Security exceptions are human decisions: record them at the `review` or `deploy` gate, never
  inside the security phase alone.
- Incident-triggered security work follows `security-incident-response.md`, not this phase.