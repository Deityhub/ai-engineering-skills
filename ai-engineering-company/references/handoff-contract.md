# Handoff Contract — Phase Artifacts, Evidence, and Verdicts

Every lifecycle phase produces an artifact and records evidence. This contract is the single
source of truth for what phases emit; domain skills keep their internal checklists but must
express outcomes in this format.

## Phase artifact contract

Each phase in `assets/registry.json` declares:

| Field | Meaning |
|---|---|
| `skill` | Owning skill that performs the work |
| `artifacts` | Logical artifact names the phase must record (e.g. `plan.md`) |
| `gate` | Human gate that must be approved before the next phase may start |
| `guidance` | Reference documents the executor should load for this phase |

Artifacts are logical names, not required file paths. An artifact is satisfied by an evidence
entry recorded via `scripts/lifecycle.py record <phase> <artifact>` with:

- `--file <path>` (optional): a real file produced by the work; its SHA-256 is recorded.
- `--exit-code <n>` (default `0`): exit status of the command or check that produced the artifact.
  A non-zero exit code marks the phase `failed` and blocks all downstream phases.
- `--summary <text>`: what was observed (required when no `--file` is given).
- `--log <path>` (optional): raw command output retained for audit.

## Evidence ledger

Evidence is appended to `<repo>/.ai-company/evidence.jsonl`. Each line conforms to
`assets/schemas/evidence.schema.json`. The ledger is the only source of "what happened";
`verify` refuses to complete a phase when a required artifact lacks a successful evidence entry.

Rules:

1. Never record evidence for work you did not perform or observe.
2. Never mark a phase verified based on a passing suite as evidence for behavior outside that suite.
3. A recorded non-zero exit code fails the phase; retry with `phase start <phase>` after fixing.
4. Evidence entries are immutable; corrections are new entries.

## Run state

`<repo>/.ai-company/state.json` conforms to `assets/schemas/run-state.schema.json`. Phase
statuses: `pending`, `running`, `completed`, `failed`, `na` (conditional phase deliberately
skipped with a reason). Gate statuses: `pending`, `approved`, `rejected`. A gate may only be
decided after its `after_phase` is `completed` or `na`.

## Verdict vocabulary (single source of truth)

Owned by `review-validation`. Every review-style output uses exactly these verdicts:

| Verdict | Meaning |
|---|---|
| `pass` | Acceptance criteria covered, executable checks succeed, no unresolved findings |
| `pass-with-caveats` | Required behavior demonstrated; limitations/unverified areas listed |
| `fail` | A criterion fails, a required check fails, or a critical issue exists |

Anything not observed or reproducible is `unknown` and can never be reported as passing.
Domain skills (security, AI, design) emit findings in the same severity vocabulary
(`critical`, `major`, `minor`) plus `file:line` locations so the `review` phase can consume them.

## Human gates

Exactly four gates exist (defined once in `assets/registry.json`):

1. `plan` — after the `plan` phase, before implementation.
2. `review` — after the `review` verdict, before commit/PR.
3. `deploy` — after `release-ready`, before merge/production deploy.
4. `close` — after `post-release`, before closure.

`scripts/lifecycle.py approve|reject <gate>` records decisions in run state. No other mechanism
may advance a gated phase. Interactive checkpoint files (timeouts, escalation) are handled by
`scripts/checkpoint.py`.

## Review findings and triage

The `review` phase emits structured findings (owned by `review-validation`): JSON entries with
`id`, `severity` (`critical`/`major`/`minor`/`nit`), `category`, `title`, `file`, `line`,
`description`, `evidence`, `suggested_fix`. `review-validation/scripts/triage-findings.py` turns
them into a severity-grouped feedback report with per-finding fix prompts and validates the
user's `fix`/`ignore`/`defer` decisions (criticals may only be fixed; ignore/defer require a
reason). Verdict semantics: an unresolved critical means `fail` (before triage, and at re-review);
after valid decisions, criticals are necessarily marked `fix`, so the recommendation reflects the
post-fix state — ignored/deferred majors cap at `pass-with-caveats`, otherwise `pass`.

Findings marked `fix` route back via `scripts/lifecycle.py rework <phase> --reason "..."`:
rework resets the named phase and all later phases to pending, resets their gate approvals, and
advances their evidence epochs — the ledger is preserved, but pre-rework evidence never satisfies
`verify`, so reworked phases require fresh evidence. The `review` gate may not be approved while
criticals are open. A rejected gate makes `resume` return a `rework` action naming the gated
phase (gates can never be approved after rejection).

## Multi-agent DAGs

When work is decomposed into parallel command-backed nodes, use `scripts/run-dag.py` (state,
resume, checkpoint pausing) and `scripts/consensus.py` (weighted voting) for synthesis. DAG node
outputs must satisfy the same evidence rules before feeding the next node.

## Agent execution observability

Every agent or phase execution should emit a trace event so runs are debuggable and costs
attributable:

```json
{
  "trace_id": "abc123",
  "run_id": "<lifecycle run_id>",
  "phase": "build",
  "agent": "coder",
  "skill": "staff-engineer",
  "input_tokens": 2847,
  "output_tokens": 1203,
  "duration_ms": 45230,
  "model": "<model id>",
  "validation": {"schema": true, "policy": true, "critic": true, "issues": []},
  "evidence_refs": [".ai-company/evidence.jsonl#<n>"],
  "checkpoint": false
}
```

Key targets: first-attempt success >95%, context compression ratio >10:1, token cost tracked per
run against the plan's budget. Trace events complement — never replace — the evidence ledger.

## Context compression levels

Handoff briefs use the shared `scripts/compress-context.py`:

| Level | Tokens | Use case |
|---|---|---|
| L1 | <500 | Coordinator → human: decision, next steps, blockers |
| L2 | <1,500 | Agent → agent with critical findings only |
| L3 | <3,000 | Default agent-to-agent handoff |
| L4 | full | Debugging only; never a handoff default |