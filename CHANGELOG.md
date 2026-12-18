# Changelog

All notable changes to this project will be documented here. The project has no prior version tags or release history yet.

## [Unreleased]

### Fixed

- Fixed crash paths in existing skill scripts and made their error handling consistent.

### Added

- Added parallel agent execution across the delivery lifecycle: `registry.json` phases accept
  `depends_on` (the four conditional phases depend only on `plan`), `lifecycle.py` allows
  concurrent phase runs with flock-serialized, atomically saved state, adds a `runnable` command
  and `concurrent_with` hints, and makes `rework` reset transitive dependents instead of an order
  suffix. `run-dag.py` now launches every ready DAG node concurrently (`--max-parallel`), drains
  in-flight nodes on failure, and captures per-node output under `<dag>.runs/`. Prompt-level
  fan-out contract documented in `SKILL.md` and `references/capability-registry.md`; worked intake
  fan-out example at `assets/dags/intake-fanout.json`. Nodes launch in their own process group
  where POSIX `setsid` exists, and interrupt/error cleanup terminates the whole group (falling
  back to the direct child elsewhere, and to SIGKILL when SIGTERM is ignored), so grandchildren of
  group-owned nodes cannot outlive the run.
- Added `ai-engineering-company/scripts/lifecycle.py`: a real lifecycle state machine (phases,
  evidence ledger, four human gates, resume) that replaces the simulated full-lifecycle script.
- Added the canonical capability registry (`assets/registry.json`) with
  `references/capability-registry.md` and `references/handoff-contract.md` as the single source
  of truth for phase artifacts, evidence rules, and verdict vocabulary.
- Added lifecycle capability references: QA test strategy and release acceptance
  (`review-validation`), post-launch measurement and documentation ownership
  (`product-engineering`), data/migration lifecycle (`staff-engineer`), deploy adapters and SRE
  practices (`platform-engineer`), and security/AI handoff contracts.
- Added `product-engineering/scripts/check-instrumentation.py` and lifecycle harness-backed evals
  with pytest coverage for gate enforcement and failure propagation.
- Added in-depth code review to `review-validation`: `references/code-review-checklist.md`
  (correctness/logic, control flow, data/contracts, concurrency, security basics, performance,
  tests, readability) with structured findings output.
- Added review findings triage: `review-validation/scripts/triage-findings.py` generates
  severity-grouped feedback with per-finding fix prompts and validates fix/ignore/defer
  decisions (criticals may only be fixed; ignore/defer require reasons); protocol in
  `references/review-feedback.md`.
- Added `lifecycle.py rework <phase> --reason` to route review fixes back through the lifecycle
  (resets the phase and later phases plus their gate approvals; preserves the evidence ledger).
- Added deterministic helper scripts and an evaluation harness for checking skill behavior.
- Added the `review-validation`, `ai-engineering`, and `security-engineering` skills.
- Added `skill-author` guidance, templates, and a standard-library package validator.
- Added a `skills/` discovery index so GitHub CLI can discover root-level skills as a unit.

### Changed

- Restructured the delivery catalog to 7 orchestrator-routed skills; `skill-author` is now
  repo-internal. `agentic-orchestration` delivery mechanics (DAG runner, consensus, checkpoints,
  context compression) moved into `ai-engineering-company` as `run-dag.py`, `consensus.py`,
  `checkpoint.py`, and the canonical `compress-context.py`.
- Rewrote the root `SKILL.md`, `universal-prompt.md`, and routing rules around registry-driven
  routing; all six delivery skills (including security, AI, and review) are now routable.
- `generate-prd.py` now emits the merged lifecycle plan artifact (test strategy + rollback plan
  sections); `check-acceptance.py` can cross-reference the lifecycle evidence ledger.
- Aligned script documentation and command-line flags with the actual implementations.
- Standardized evaluation cases around shared metadata, input, expected outcomes, and success criteria.
- Documented GitHub CLI, local, and manual symlink installation, plus semantic versioning and pinned installs.

### Removed

- **Breaking:** removed the `agentic-orchestration` skill. Migration map: DAG execution →
  `ai-engineering-company/scripts/run-dag.py`; consensus → `consensus.py`; checkpoints →
  `checkpoint.py`; handoff compression → `compress-context.py`; patterns →
  `ai-engineering-company/references/orchestration-patterns.md` and `agent-systems.md`. Existing
  symlinks to the old folder will dangle; reinstall from the `skills/` discovery index.
- Removed simulated scripts `full-lifecycle.py` and `deploy.py` (hard-coded results and stub SLO
  checks); use `lifecycle.py`, which records only observed results.
- Removed duplicate context compressors (`staff-engineer/scripts/optimize-context.py`,
  `design-skill/scripts/compress-context.py`) in favor of the canonical root script.
- Removed `references/delegation-protocol.md` (superseded by `handoff-contract.md`; gate counts
  now defined once in the registry).
