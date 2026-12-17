# Capability Registry

`assets/registry.json` is the single source of truth for the delivery lifecycle. Everything the
orchestrator knows about phases, owners, artifacts, and gates is declared there — docs, routing,
and `scripts/lifecycle.py` all derive from it. Do not duplicate phase lists in prose.

## Structure

| Section | Purpose |
|---|---|
| `gates` | The exactly-four human gates, each bound to the phase it follows (`plan`, `review`, `deploy`, `close`) |
| `capabilities` | Conditional phase selectors: `ui`, `security`, `ai`, `data` — each maps to a phase and owning skill |
| `phases` | Ordered phases with `skill`, `artifacts`, optional `gate`, optional `capability`, and `guidance` references |

## Phase order (default run)

```
intake → plan[gate:plan] → build → verify → review[gate:review] → docs
       → release-ready[gate:deploy] → deploy → post-release[gate:close] → done
```

Conditional phases insert after `plan` when their capability is selected at `init`:

| Capability | Phase | Owner | Activates when |
|---|---|---|---|
| `ui` | ui-design | design-skill | User-facing UI changes |
| `security` | security-assurance | security-engineering | Auth, sensitive data, trust boundaries, public exposure |
| `ai` | ai-assurance | ai-engineering | Prompts, models, RAG, tool calling, guardrails, evals |
| `data` | data-migration | staff-engineer | Schema/state migrations, backfills, data pipelines |

A selected conditional phase that turns out not to apply is marked `na` with a recorded reason;
required phases can never be skipped.

## Rules for changing the registry

1. Adding a phase requires: owning skill, artifact names, guidance references, and (if gated) a
   gate bound to it. Update this doc and `references/handoff-contract.md` in the same change.
2. Gate semantics never change per run: gates are decided only after their `after_phase`
   completes, and a pending/rejected gate blocks the next phase.
3. Skill names must match installed skill directory names.
4. `scripts/lifecycle.py` validates registry structure on load (duplicate phases, unknown gate
   phases, unknown capabilities) — malformed registries fail fast.