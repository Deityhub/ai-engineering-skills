# Documentation Ownership

Owns the `docs` phase: the documentation surface must change with behavior, in the same delivery
run — not "later".

## Documentation surface checklist

For every user-facing or operational change, confirm each applicable item is updated or explicitly
marked not-affected in `docs-update.md`:

| Surface | When required |
|---|---|
| README / setup guide | New dependency, env var, build step, or first-run behavior changes |
| API / reference docs | Any endpoint, schema, flag, or config surface changes |
| User guide / help content | User-visible workflow changes |
| Migration / upgrade guide | Breaking changes, schema migrations, config format changes |
| Runbook | New failure mode, alert, or rollback path |
| Known issues / troubleshooting | Accepted limitations, workarounds, intermittent failures |
| Changelog | Every shipped change (see company skill `references/release-management.md`) |
| Support handoff | New support questions expected; add to FAQ/macros |

## Freshness rules

1. The `docs` phase records evidence that each affected surface was updated in this run (file
   paths + commit), or why it was not affected.
2. Behavior changes without a docs update fail the `docs` phase verification.
3. Docs that reference commands or flags must stay executable: the repo's
   `scripts/verify-docs.py` pattern (documented CLI vs `--help`) applies to the target project's
   docs when such tooling exists.
4. Stale-doc detection: any doc citing a removed feature, flag, or endpoint is a defect, tracked
   like a bug.

## Writing standards

- Lead with the task the reader is doing; explain why only when the choice matters.
- Every code sample must be copy-paste runnable against the shipped version.
- Prefer updating existing docs over creating new ones; one canonical page per topic.
- Mark preview/unstable behavior explicitly so users are not surprised by changes.