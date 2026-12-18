# AI Engineering Company — Root Entrypoint Skill

**Tool-agnostic root entrypoint** for Antigravity, Claude Code, Codex, OpenCode, Cursor, Goose,
and other AI clients. Takes any build request and carries it through a state-machine lifecycle —
intake → plan → build → verify → independent review → docs → staged release → post-release
outcome check — with a real evidence ledger and four human gates.

---

## Execution model

- `scripts/lifecycle.py` is the **state authority, evidence ledger, and gate enforcer**. It never
  performs engineering work and never fabricates results.
- The AI client (or a human) executes each phase with real tools, then records what actually
  happened: commands, exit codes, artifacts. Phases cannot complete, and later phases cannot
  start, without successful evidence and approved gates.
- State persists in `<repo>/.ai-company/` (`state.json` + `evidence.jsonl`); add it to the
  target project's `.gitignore`.

## Quick Start

```bash
# Initialize a run (select capabilities implied by the request)
python3 scripts/lifecycle.py init "Add real-time notifications with WebSocket fallback" --repo /path/to/project --capabilities ui,security

# Phase loop
python3 scripts/lifecycle.py phase start intake
python3 scripts/lifecycle.py record intake baseline.md --summary "baseline established" --exit-code 0
python3 scripts/lifecycle.py verify intake
python3 scripts/lifecycle.py approve plan

# At any point: what's next?
python3 scripts/lifecycle.py status
python3 scripts/lifecycle.py resume
```

In any AI tool without native skills, copy the system prompt from `universal-prompt.md`.

## Lifecycle

```
intake → plan[GATE] → (ui-design) (security-assurance) (ai-assurance) (data-migration)
       → build → verify → review[GATE] → docs → release-ready[GATE] → deploy
       → post-release[GATE] → done
```

- Phases, owning skills, required artifacts, and gates are declared once in
  `assets/registry.json` (see `references/capability-registry.md`).
- Conditional phases activate via capabilities selected at `init`: `ui`, `security`, `ai`, `data`.
- Phases are dependency-driven (`depends_on` in the registry): the conditional phases all depend
  only on `plan`, so `runnable` lists them together and concurrent agents can run them in
  parallel. State mutations are lock-serialized and `state.json` is written atomically.
- Gates: `plan` (before implementation), `review` (before commit/PR), `deploy` (before
  merge/production), `close` (after post-release verification).

## Delivery skills (routed by the registry)

| Skill | Lifecycle role |
|-------|----------------|
| `product-engineering` | plan, docs, post-release measurement and close-out |
| `design-skill` | ui-design phase (conditional) |
| `staff-engineer` | build, data-migration (conditional) |
| `security-engineering` | security-assurance phase (conditional) |
| `ai-engineering` | ai-assurance phase (conditional) |
| `review-validation` | verify (test strategy) + review (independent verdict) |
| `platform-engineer` | release-ready, deploy |

## Scope tiering

- **Tier 1 — Fast path**: single-concern edits go directly to one specialist skill; the lifecycle
  is optional. Commit/PR/deploy still require explicit human approval.
- **Tier 2 — Feature**: full lifecycle with implied capabilities.
- **Tier 3 — System**: full lifecycle plus in-phase parallel decomposition via `run-dag.py` and
  `consensus.py`.

## Scripts

| Script | Purpose |
|--------|---------|
| `lifecycle.py` | State machine: init/phase/record/verify/approve/reject/na/close; evidence ledger |
| `run-dag.py` | Command-backed DAGs: launches every ready node concurrently, resume + checkpoint pausing |
| `consensus.py` | Weighted voting, quorum, veto rules for high-stakes decisions |
| `checkpoint.py` | Human checkpoints with timeout/auto-reject/escalate |
| `compress-context.py` | Canonical ≤3k-token handoff compression shared by all skills |
| `create-pr.py` | PR creation with lifecycle-aware body template |
| `auto-merge.py` | Consensus-gated merge (still requires real CI checks and human approval) |
| `tag-release.py` | Semantic version tagging + changelog generation |

## File structure

```
ai-engineering-company/
├── SKILL.md                     # Native manifest + workflow
├── universal-prompt.md          # Portable system prompt (COPY THIS)
├── PORTABILITY.md               # Client setup guide
├── references/
│   ├── capability-registry.md   # How the registry works
│   ├── handoff-contract.md      # Artifacts, evidence, verdicts, gates (single source of truth)
│   ├── routing-rules.md         # Registry-driven routing
│   ├── orchestration-patterns.md# DAG/coordination patterns
│   ├── agent-systems.md         # Building multi-agent products
│   ├── git-workflow.md          # Branch/commit/PR/merge conventions
│   └── release-management.md    # Versioning, changelogs, rollback, post-release
├── scripts/                     # See table above
├── assets/
│   ├── registry.json            # Canonical capability registry
│   ├── schemas/                 # run-state + evidence JSON schemas
│   └── templates/               # plan.md, pr-template.md, release-notes.md
└── evals/                       # Harness-backed + model-dependent evals
```

## Requirements

| Requirement | Version |
|-------------|---------|
| Python | 3.10+ |
| Git | 2.30+ (for git workflow helpers) |
| GitHub CLI (gh) | 2.0+ (optional, for PR/merge automation) |

## License

MIT — see `LICENSE.txt`.

## Philosophy

> **We don't build features. We build a company that builds features.**

Every request is routed by a canonical registry, every phase produces recorded evidence, every
irreversible action passes a human gate, and the loop closes at outcome verified — metrics,
feedback, and an adopt/iterate/rollback/retire decision, not a deployment log.