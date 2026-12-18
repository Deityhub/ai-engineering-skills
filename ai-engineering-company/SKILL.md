---
name: ai-engineering-company
description: |
  AI Engineering Company — Root entrypoint for end-to-end software delivery. Takes any build request from intake to released-and-verified software through a state-machine lifecycle: plan → build → verify → independent review → docs → staged release → post-release outcome check. Enforces real evidence (commands, exit codes, artifacts) and four human gates; routes to specialized skills (Product, Design, Staff Engineer, Security, AI, Platform, Review) via a canonical capability registry.

  **Trigger when user:** wants to build any software feature, product, or system end to end; has an idea/problem to solve and needs it planned, built, tested, reviewed, released, and measured; wants agentic multi-skill delivery with validation loops and human approval gates; wants automated git/PR/release workflow with evidence.

  **Do NOT trigger for:** single-skill questions (route to the specialist directly), pure Q&A, non-software tasks.

  Provides: lifecycle state machine (scripts/lifecycle.py), capability registry, evidence ledger, handoff contract, git/release workflow, consensus and checkpoint tooling, and tool-agnostic operation across Antigravity, Claude, Codex, OpenCode, and other AI clients.
compatibility: "python3 >=3.10 (scripts), git, gh (optional)"
---

# AI Engineering Company

Take any request from intake to released-and-verified software. This skill is the entry point and
orchestrator; specialized skills do the domain work.

## Execution model (read first)

- `scripts/lifecycle.py` is the **state authority, evidence ledger, and gate enforcer**. It runs
  no engineering work and fabricates nothing.
- **You (the AI client) execute each phase**: load the phase's guidance, do the work with real
  tools, then record what actually happened — real commands, real exit codes, real artifacts.
- A phase completes only when `verify` finds successful evidence for every declared artifact.
  Later phases cannot start until prerequisites complete and their human gates are approved.
- Never claim a result you did not observe. Unknown stays unknown.

## Workflow

1. **Init**: `python3 scripts/lifecycle.py init "<request>" [--repo <path>] [--capabilities ui,security,ai,data]`
   - Select capabilities from the request: `ui` (user-facing UI), `security` (auth/sensitive data/
     trust boundaries/public exposure), `ai` (prompts/models/RAG/tools/guardrails), `data`
     (schema/state migrations). See [capability-registry.md](./references/capability-registry.md).
2. **Phase loop**: `runnable` lists every phase that can start now. For each, `phase start <name>`
   prints the instruction pack (owning skill, guidance, required artifacts, gate). Do the work,
   then `record <phase> <artifact> ...` with evidence, then `verify <phase>`. When several phases
   are runnable, run them concurrently in separate agents (next section).
3. **Gates**: after a gated phase completes, present its summary to the human and run
   `approve <gate>` or `reject <gate> --reason "..."`. Gates: `plan`, `review`, `deploy`, `close`.
4. **Close**: when all phases are completed/na and the `close` gate is approved, run `close`.
   The run ends at **outcome verified**, not at deployment.
5. **Resume anytime**: `status` and `resume` report exactly what to do next; state persists in
   `<repo>/.ai-company/` (add it to the target repo's `.gitignore`).

## Parallel agent execution

The lifecycle is dependency-driven, not order-driven: a phase may start as soon as its registry
dependencies (`depends_on`; default: every earlier phase) are resolved and the human gates on its
ancestors are approved. Phases with no shared dependency therefore run concurrently.

- **Fan-out**: run `python3 scripts/lifecycle.py runnable`. When it lists more than one phase,
  spawn one concurrent agent per phase (client-native: background tasks, subagents, or separate
  processes). Each agent owns exactly one phase — `phase start <name>`, the work, then
  `record`/`verify` for that phase only. `phase start` also reports `concurrent_with` siblings.
- **Fan-in**: once every spawned agent has verified its phase, re-run `runnable` (or `resume`) and
  continue; `build` waits for all selected capability phases.
- **Within a phase**: independent command-backed steps fan out through
  [run-dag.py](./scripts/run-dag.py), which launches every ready DAG node at once
  (`--max-parallel` bounds concurrency). [assets/dags/intake-fanout.json](./assets/dags/intake-fanout.json)
  is a worked intake-reconnaissance example.
- **Safety**: every state mutation takes an exclusive lock (`.ai-company/state.lock`) and
  `state.json` is written atomically, so concurrent agents cannot corrupt the run. Evidence is
  per-phase and per-artifact; agents never write each other's phases.

## Scope tiering

- **Tier 1 — Fast path**: bugfix, single-file edit, isolated refactor. Work directly with the
  relevant specialist skill; the lifecycle is optional overhead. Commit/PR/deploy still require
  explicit human approval ([git-workflow.md](./references/git-workflow.md)).
- **Tier 2 — Feature**: multi-file feature or API/UI flow. Full lifecycle with the capabilities
  the request implies.
- **Tier 3 — System**: new product or cross-cutting architecture. Full lifecycle plus
  multi-agent decomposition inside phases via [run-dag.py](./scripts/run-dag.py) and
  [consensus.py](./scripts/consensus.py).

## Routing to delivery skills

Routing is registry-driven: each phase in [assets/registry.json](./assets/registry.json) names
its owning skill. Delivery skills: `product-engineering` (plan, docs, post-release),
`design-skill` (UI phase), `staff-engineer` (build, data-migration), `security-engineering`
(security phase), `ai-engineering` (AI phase), `review-validation` (verify + review),
`platform-engineer` (release-ready, deploy). Rules: [routing-rules.md](./references/routing-rules.md).

## Contracts and references

- [handoff-contract.md](./references/handoff-contract.md) — phase artifacts, evidence rules,
  verdict vocabulary, gates, observability. Single source of truth.
- [capability-registry.md](./references/capability-registry.md) — how the registry works.
- [agent-systems.md](./references/agent-systems.md) — building multi-agent *products*.
- [orchestration-patterns.md](./references/orchestration-patterns.md) — DAG/coordination patterns.
- [git-workflow.md](./references/git-workflow.md), [release-management.md](./references/release-management.md) — branch/PR/release conventions.

## Scripts

| Script | Purpose |
|---|---|
| `scripts/lifecycle.py` | State machine: init/runnable/phase/record/verify/approve/close, evidence ledger, concurrent phases |
| `scripts/run-dag.py` | Command-backed DAGs: launches every ready node concurrently, resume + checkpoint pausing |
| `scripts/consensus.py` | Weighted voting, quorum, veto rules |
| `scripts/checkpoint.py` | Human checkpoints with timeout/auto-reject/escalate |
| `scripts/compress-context.py` | Canonical ≤3k-token handoff compression (shared by all skills) |
| `scripts/create-pr.py`, `scripts/auto-merge.py`, `scripts/tag-release.py` | Git/PR/release helpers (gated) |

Templates: [plan.md](./assets/templates/plan.md) (single plan artifact),
[pr-template.md](./assets/templates/pr-template.md), [release-notes.md](./assets/templates/release-notes.md).