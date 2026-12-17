# SRE Practices — SLOs, Error Budgets, Incident Response, Chaos

Companion to `kubernetes-patterns.md` and the observability guidance in `universal-prompt.md`.
Used by the `release-ready` and `deploy` phases and by incident work.

## SLOs and error budgets

1. Pick SLIs the user feels: availability, latency (p50/p95/p99), correctness, freshness.
2. Set SLOs from user expectations, not infrastructure comfort (e.g. 99.9% monthly availability,
   p99 < 300ms). Validate with `scripts/check-slos.py`.
3. Error budget = 1 − SLO. Budget spend governs release velocity:
   - Healthy budget → ship normally.
   - Budget burning fast (e.g. >2x burn rate over 1h) → pause feature deploys, prioritize
     reliability work.
   - Budget exhausted → only reliability fixes and risk-accepted changes.
4. Every service owns: SLO definition, dashboard, burn-rate alerts, and a named owner.

## Alerting

- Alert on **symptoms** (SLO burn, user-visible errors), not causes (CPU, disk) unless the cause
  guarantees user harm.
- Every alert maps to a runbook section and an action; an alert nobody can act on is noise — fix
  or delete it.
- Severity ladder: SEV-1 (user-facing outage/data loss) page immediately; SEV-2 (degraded,
  workaround exists) page during business hours; SEV-3 (internal) ticket only.

## Incident response

1. **Detect & declare**: declare severity, open an incident channel, assign an incident commander
   (IC) who does not debug.
2. **Mitigate first**: rollback (flag off → revert → migration down → restore), scale, circuit
   break, shed load. Diagnosis happens after or in parallel — mitigation buys time.
3. **Communicate**: status updates at a fixed cadence to stakeholders; external status page when
   user-facing.
4. **Resolve & verify**: confirm SLOs/metrics returned to baseline with recorded evidence.
5. **Postmortem** (blameless, within 5 business days for SEV-1/2): timeline, impact, root cause,
   what went well/poorly, action items with owners and deadlines. Track actions to completion —
   an untracked action item is an open risk.
6. Feed recurring incident patterns back into the roadmap (reliability work competes for budget
   like any other bet).

## Chaos and resilience testing

- Test failure modes before users find them: dependency outage, latency injection, pod/node kill,
  region loss (for multi-region), traffic spike.
- Run chaos experiments in staging first; production experiments require the `deploy`-style gate
  and a documented abort condition.
- Game days: periodically rehearse the rollback path declared in `deploy-adapters.md`.

## Capacity and cost

- Load-test against declared SLOs; find the knee, set autoscaling bounds below it.
- Rightsize from observed usage, not defaults; review cost monthly (FinOps) without silently
  degrading SLOs.