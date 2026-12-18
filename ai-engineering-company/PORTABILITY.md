# AI Engineering Company — Portability Guide

## Universal Prompt

Copy `/skills/ai-engineering-company/universal-prompt.md` into **any** AI tool:

- **Claude Code**: `.claude/CLAUDE.md` or project `CLAUDE.md`
- **Codex**: `AGENTS.md`
- **Gemini**: System Instructions
- **Cursor**: Settings → Rules for AI
- **Copilot**: `.github/copilot-instructions.md`
- **Goose**: `load_skill("ai-engineering-company")`

## References (portable markdown)

All files in `/references/` are plain markdown — readable anywhere:

- `capability-registry.md` — how the lifecycle registry works
- `handoff-contract.md` — phase artifacts, evidence rules, verdict vocabulary, gates
- `routing-rules.md` — registry-driven skill selection
- `orchestration-patterns.md` — DAG and coordination patterns
- `agent-systems.md` — building multi-agent products
- `git-workflow.md` — branch, commit, PR, merge, release conventions
- `release-management.md` — versioning, changelogs, rollback, post-release

## Scripts (Python 3.10+, zero external dependencies)

```bash
# Lifecycle state machine (state authority, evidence ledger, gate enforcer)
python3 scripts/lifecycle.py init "Add real-time notifications" --repo . --capabilities ui,security
python3 scripts/lifecycle.py phase start intake
python3 scripts/lifecycle.py record intake baseline.md --summary "baseline established"
python3 scripts/lifecycle.py verify intake
python3 scripts/lifecycle.py approve plan
python3 scripts/lifecycle.py status
python3 scripts/lifecycle.py resume

# Supporting tooling
python3 scripts/run-dag.py --dag dag.json --agents-dir agents/      # concurrent ready nodes, resume, checkpoints
python3 scripts/lifecycle.py runnable                               # phases startable now (fan-out point)
python3 scripts/consensus.py --votes votes.json --rule production_deploy
python3 scripts/checkpoint.py --type approval --context ctx.md --output cp.json
python3 scripts/compress-context.py --review report.md --level L3 --budget 3000 --output handoff.md
python3 scripts/create-pr.py --title "feat: Add notifications" --context context.json
python3 scripts/tag-release.py --level minor --changelog CHANGELOG.md
```

All scripts support `--help`. `lifecycle.py` supports `--json` for machine-readable output
(including errors) and exits 1 on verification failure, 2 on state/usage errors.

## Behavior without external tools

| Capability | Without git/gh/cloud CLIs |
|------------|---------------------------|
| Lifecycle state machine | Fully functional (pure stdlib, no git required) |
| `create-pr.py` / `auto-merge.py` / `tag-release.py` | Fail with the underlying tool's error; they never simulate |
| Deploy phase | Requires project-declared commands (`platform-engineer/references/deploy-adapters.md`); unknown paths block the phase |

There is no simulation mode: the lifecycle records only what actually ran.

## Minimal viable usage (any AI)

Paste `universal-prompt.md`'s system prompt into any tool. Without the scripts, keep an equivalent
evidence ledger by hand (commands, exit codes, artifacts per phase) and honor the four human
gates. The contract is identical; only the state store differs.

## Sub-skill dependencies

This skill orchestrates the delivery skills (install alongside):

- `product-engineering` — plan, docs, post-release
- `design-skill` — UI phase (conditional)
- `staff-engineer` — build, data-migration (conditional)
- `security-engineering` — security phase (conditional)
- `ai-engineering` — AI phase (conditional)
- `review-validation` — verify + review
- `platform-engineer` — release-ready, deploy

## Version compatibility

| Component | Minimum |
|-----------|---------|
| Python | 3.10 |
| Git | 2.30+ (git helpers only) |
| GitHub CLI (gh) | 2.0+ (PR/merge automation only) |