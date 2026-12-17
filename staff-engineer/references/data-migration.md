# Data & Migration Lifecycle

Owns the `data-migration` phase of the delivery lifecycle. Any change to database schema, stored
state, event payloads, or data pipelines goes through this playbook before and during `build`.

## Migration pattern: expand → backfill → contract

1. **Expand**: add the new column/table/field alongside the old one. Both versions work. No
   behavior depends on the new shape yet. Deploy.
2. **Backfill**: populate the new shape from the old one in batches.
   - Backfills must be **idempotent**: safe to rerun after interruption (upsert / conditional
     write / checkpoint table), batched with a bounded rate, and observable (progress + errors).
   - Validate concurrently: row counts, checksums, or sampled comparisons between old and new.
3. **Contract**: only after the backfill is verified and all code reads/writes the new shape,
   remove the old one. Removing is a separate deploy from anything that reads it.

Never combine expand and contract in one release. A migration that cannot be rolled back midway
is a design bug, not an operational one.

## Required artifacts for the phase (`migration-plan.md`)

- [ ] Old shape, new shape, and the expand/backfill/contract split with deploy points
- [ ] Compatibility window: which code versions run against which shape
- [ ] Backfill design: batching, idempotency mechanism, rate limit, progress observability
- [ ] Validation queries (counts, checksums, samples) and their expected results
- [ ] Rollback path per step, including the point of no return, if any
- [ ] Backup/restore test: a restore was actually performed and verified in staging, with date
- [ ] Data-retention impact: does the change create, move, or expose personal data? (if yes, run
      the security/privacy checks from `security-engineering`)

## Zero-downtime rules

- Additive changes first; never rename in place (add → dual-write → switch reads → drop).
- Migrations that lock tables or hold long transactions need an explicit maintenance-window plan.
- Index changes on hot tables: consider concurrent index creation per database semantics.
- Application code must tolerate missing/extra columns during the compatibility window.

## Failure handling

- A failed backfill stops the migration, never the service: old shape keeps serving.
- Record the failure state (last checkpoint, error sample) as evidence; resume is rerun, not patch.
- Data corruption discovered post-deploy: follow the rollback hierarchy (company skill
  `references/release-management.md`) — flag off → revert → migration down → restore.

## Analytics and pipelines

For event/analytics pipeline changes, apply the same contract thinking: versioned event schemas,
dual-emission during transition, and `product-engineering/scripts/check-instrumentation.py` to
verify declared events exist before release.