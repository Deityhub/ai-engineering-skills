# Review Feedback & Triage

How review findings become user-facing feedback, user decisions, and a fix loop. The review
phase produces findings; this protocol turns them into a severity-grouped report, collects the
user's fix/ignore/defer decision per finding, and routes fixes back through the lifecycle.

## Findings format (structured, machine-readable)

The reviewer emits findings as JSON (one file per review run, e.g. `.ai-company/findings.json`):

```json
{
  "findings": [
    {
      "id": "F1",
      "severity": "critical",
      "category": "correctness",
      "title": "Off-by-one drops the last record",
      "file": "src/report.py",
      "line": 42,
      "description": "Loop uses range(len(rows) - 1), silently skipping the final row.",
      "evidence": "read src/report.py:38-45; test_report.py has no case for single-row input",
      "suggested_fix": "Use range(len(rows)) and add a single-row regression test."
    }
  ]
}
```

Required per finding: `id` (unique), `severity` (`critical` | `major` | `minor` | `nit`),
`category` (from the code-review checklist), `title`, `file`, `line`, `description`,
`suggested_fix`. `evidence` should cite the command or inspection that produced the finding
(evidence-standards.md applies). Severity follows the impact table in
[code-review-checklist.md](./code-review-checklist.md).

## Feedback report

Generate the user-facing report with the deterministic script:

```bash
python3 scripts/triage-findings.py --findings findings.json --report feedback.md
```

The report groups findings by severity (critical → nit), each with location, description,
evidence, suggested fix, and a **copy-pasteable fix prompt**. The fix prompt scopes a fix turn:
fix only this finding, run the project's checks, record results, and stop if the fix requires
broader changes. Present the report to the user as-is; do not summarize away the criticals.

## User decisions (triage)

The user decides per finding: `fix`, `ignore`, or `defer`. Decisions are recorded as JSON:

```json
{"decisions": [{"id": "F1", "decision": "fix"}, {"id": "F2", "decision": "ignore", "reason": "path unreachable in this deployment"}]}
```

Validate and fold decisions into the report:

```bash
python3 scripts/triage-findings.py --findings findings.json --decisions decisions.json --report feedback.md
```

Policy enforced by the script:

| Rule | Behavior |
|---|---|
| Every finding needs exactly one decision | Missing/unknown/duplicate id → error (exit 1) |
| `critical` may only be `fix` | ignore/defer on a critical → policy violation (exit 1) |
| `ignore` / `defer` require a reason | Missing reason → error (exit 1) |
| Verdict recommendation | Before triage, any critical → `fail`. After valid decisions, criticals are necessarily `fix`, so the recommendation reflects the post-fix state: ignored/deferred major caps at `pass-with-caveats`, otherwise `pass` (the re-review produces the final verdict) |

Decisions are the user's to make; the script records them, never overrides them (except the
critical rule, which mirrors the verdict taxonomy).

## The fix loop

Findings marked `fix` route back through the lifecycle — the review gate is **not** approved
while criticals are open:

1. Run `ai-engineering-company/scripts/lifecycle.py rework <phase> --reason "review findings F1,F3"`
   — normally `build`, or the conditional phase that owns the finding (e.g. `data-migration`).
   Rework resets the named phase and everything after it to pending, resets their gate approvals,
   and advances their evidence epochs: the ledger is preserved, but pre-rework evidence no longer
   satisfies `verify`, so every reworked phase needs fresh evidence.
2. The fix turn applies the per-finding fix prompts (one finding per turn keeps diffs reviewable).
3. `verify` re-runs the test strategy; `review` re-reviews the new diff — the checklist walk is
   repeated for the changed scope, and previously fixed findings are spot-checked, not re-litigated.
4. New triage → new decisions. The `review` gate is approved only when the triage report shows no
   unresolved criticals and the verdict document links the final report.

Ignored/deferred findings travel with the run: deferred items need a ticket reference in the
reason; ignored majors must appear as caveats in `review-verdict.md` and the PR body.

## Verdict document

`review-verdict.md` (the lifecycle `review` artifact) contains: the verdict, the link/path to
`findings.json` and the triaged `feedback.md`, the category walk from the checklist (including
categories skipped and why), and the caveats list. The verdict never contradicts the triage
report: an unresolved critical in the report means `fail`, full stop.