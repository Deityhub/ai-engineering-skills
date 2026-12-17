# Routing Rules — Registry-Driven Skill Selection

Routing is derived from `assets/registry.json`, the single source of truth for the delivery
lifecycle. This document explains how requests map to phases, capabilities, and skills. Keyword
guessing is a fallback for human readers, never the mechanism.

## Mechanism

1. `scripts/lifecycle.py init "<request>" --capabilities <list>` builds the run from the registry:
   required phases always run; conditional phases run only when their capability is selected.
2. Capability selection is a judgment call made at intake from the request and the repository:

| Capability | Phase | Select when the request involves |
|---|---|---|
| `ui` | ui-design | User-facing components, pages, tokens, accessibility, responsive behavior |
| `security` | security-assurance | Auth/authz, sessions, tokens, personal or sensitive data, payments, uploads, public exposure, new high-risk dependencies |
| `ai` | ai-assurance | Prompts, model selection/routing, RAG, tool calling, guardrails, structured outputs, AI evaluations |
| `data` | data-migration | Database schema, stored state, event payloads, backfills, data pipelines |

3. When unsure whether a capability applies, select it — a selected phase can be marked `na`
   with a recorded reason; a missing phase cannot be added after the fact without re-planning.

## Phase ownership (from the registry)

| Phase | Skill | Gate |
|---|---|---|
| intake | ai-engineering-company | — |
| plan | product-engineering | plan |
| ui-design (conditional) | design-skill | — |
| security-assurance (conditional) | security-engineering | — |
| ai-assurance (conditional) | ai-engineering | — |
| data-migration (conditional) | staff-engineer | — |
| build | staff-engineer | — |
| verify | review-validation | — |
| review | review-validation | review |
| docs | product-engineering | — |
| release-ready | platform-engineer | deploy |
| deploy | platform-engineer | — |
| post-release | product-engineering | close |

## Scope tiering (cost control)

- **Tier 1 — Fast path**: single-concern edits (bugfix, isolated refactor). Route directly to one
  specialist skill; skip the lifecycle. Human approval is still required before commit, PR, and
  deploy (`references/git-workflow.md`).
- **Tier 2 — Feature**: multi-file feature or new flow. Full lifecycle; select only the
  capabilities the request implies.
- **Tier 3 — System**: new product or cross-cutting change. Full lifecycle plus in-phase
  parallel decomposition (`scripts/run-dag.py`, `scripts/consensus.py`).

The registry's phase order and gate bindings are enforced by `lifecycle.py`; this document and
the registry must never disagree — change the registry first, then sync the tables here.

## Ambiguity resolution

| Situation | Resolution |
|---|---|
| Request is a question, not a build | Do not route; answer directly |
| Single-discipline build | Tier 1 fast path |
| Build with unclear risk surface | Select the conservative capability set; mark phases `na` with reasons if they turn out not to apply |
| Incident/outage | Not a lifecycle run: use the incident workflow (`platform-engineer/references/sre-practices.md`, `security-engineering/references/security-incident-response.md`) |