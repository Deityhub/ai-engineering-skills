# Post-Launch — Measurement, Learning, and Close-Out

Owns the `post-release` phase and the documentation-ownership checklist for the `docs` phase.
The lifecycle ends at **outcome verified**, not at deployment.

## Instrumentation

1. Define the event taxonomy before build: event name, trigger, properties, and the metric each
   event feeds. Add events to the plan artifact (§11).
2. Verify instrumentation after deploy: declared events must exist in code/config.
   `scripts/check-instrumentation.py --events events.json --dir <source>` exits non-zero and lists
   missing events.
3. Dashboards: one view per success metric + guardrail metric, linked from the post-release review.

## Observation window

- Minimum window: one full business cycle for the feature (commonly 24h–2 weeks; state the window
  and its end date in `post-release-review.md`).
- Compare against the plan's baseline and target; guardrail metrics must not degrade.

## Experiment analysis

- If the feature shipped behind an A/B test: check sample size/power before reading results;
  report effect size and confidence, not just "winner".
- If no experiment: state that rollout observation is observational, not causal.

## Feedback triage

- Review support tickets, reviews, and analytics for the window; bucket into bugs, confusion,
  feature requests, and noise.
- New bugs found post-release follow the hotfix workflow (`references/git-workflow.md` at the
  company skill); they do not block `close` unless they invalidate the success metrics.

## Flag and rollout cleanup

- Rollout complete → keep flag until the next release, then remove flag code and dead branches.
- Rollout halted → decide rollback per the plan's rollback hierarchy and record the decision.
- Expired flags (see plan §8 expiry) must be removed; record cleanup in the changelog.

## Close-out decision (input to the `close` gate)

`post-release-review.md` must state exactly one decision with evidence:

| Decision | When |
|---|---|
| **Adopt** | Success metrics met or exceeded; guardrails healthy |
| **Iterate** | Direction right, targets missed; list concrete changes and re-measure date |
| **Roll back** | Harm exceeds value, or guardrails breached; execute rollback hierarchy |
| **Retire** | Feature unused or obsolete; schedule removal |

Feed the decision and learnings back into the roadmap (product-engineering) so the next cycle
starts from evidence, not assumptions.