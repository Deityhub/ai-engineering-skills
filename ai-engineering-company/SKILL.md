---
name: ai-engineering-company
description: |
  AI Engineering Company — Root entrypoint for building software. Orchestrates full lifecycle: strategy → design → build → test → deploy → release. Routes to specialized skills (Product, Design, Staff Engineer, Platform, Orchestration), delegates to parallel agents with validation loops, manages git workflow, ships to production.

  **Trigger when user:** wants to build any software feature, product, or system; has an idea/problem to solve; needs end-to-end delivery from concept to production; wants agentic multi-skill execution with feedback loops; wants automated git commit/merge/release.

  **Do NOT trigger for:** single-skill tasks, pure Q&A, non-software tasks.

  Provides: scope-tiered routing, lifecycle orchestration, git/release workflow, agentic delegation with validation loops, and tool-agnostic operation across Antigravity, Claude, Codex, OpenCode, and other AI clients.
compatibility: "python3 (scripts), git, gh (optional)"
---

# AI Engineering Company

Orchestrate end-to-end software delivery across specialized skills while keeping token usage proportional to task complexity.

## 1. Scope Tiering (Cost & Latency Control)

Choose the lightest tier that fits the request before spawning subagents:

| Tier | When to Use | Workflow |
| :--- | :--- | :--- |
| **Tier 1: Fast-Path** | Bugfix, single-file edit, isolated refactor, quick script | Route directly to **one** skill (`staff-engineer`, `design-skill`, or `platform-engineer`). Skip PRD, DAG, and consensus. |
| **Tier 2: Feature** | Multi-file feature, new API/UI flow | Short plan → **Gate 1 (Plan)** → 1–2 skills in parallel → targeted tests/security/a11y → **Gate 2 (Commit/PR)**. |
| **Tier 3: Full Lifecycle** | New product/system, cross-cutting architecture + UI + infra | Full DAG via `agentic-orchestration`: Product → Design → Staff Eng → Platform → Consensus → Human Gates. |

## 2. Routing to Specialized Skills

- **`product-engineering`**: Vision, PRDs, prioritization (RICE/WSJF), experiments, metrics.
- **`design-skill`**: UI/UX specs, design tokens, WCAG 2.1 AA accessibility, components.
- **`staff-engineer`**: Architecture, code, security reviews, performance, ADRs, refactoring.
- **`platform-engineer`**: Terraform/IaC, Kubernetes, CI/CD, observability, SLOs, FinOps.
- **`agentic-orchestration`**: Multi-agent DAG decomposition, compressed handoffs, weighted consensus.

For detailed routing rules and delegation contracts, read [routing-rules.md](./references/routing-rules.md) and [delegation-protocol.md](./references/delegation-protocol.md).

## 3. Model-Tiered Delegation (Tool-Agnostic)

When your AI client supports subagents or model selection:
- **Fast / lightweight models**: Deterministic script runs, linting, token/a11y audits, file discovery, test execution.
- **Standard / reasoning models**: Architecture design, threat modeling, code implementation, consensus synthesis.
- **Context compression**: Keep subagent handoff briefs concise (≤3,000 tokens: decisions, constraints, file paths, findings — never full transcripts).

## 4. Mandatory Human Approval Gates

Never bypass explicit user confirmation for irreversible actions:
1. **Plan Gate** *(Tier 2–3)*: Present problem, approach, acceptance criteria, risks, and rollback plan before implementing.
2. **Commit Gate**: Summarize diff, test results, and validation findings before `git commit`.
3. **PR Gate**: Confirm PR title, body (using project template if present), and target branch before creating a PR.
4. **Deploy Gate**: Confirm version, rollout strategy (feature flag/canary), and rollback plan before production deploy.

## 5. Scripts & Templates

Run scripts non-interactively using CLI flags (check `--help` first):
- Lifecycle & Git: [full-lifecycle.py](./scripts/full-lifecycle.py), [create-pr.py](./scripts/create-pr.py), [auto-merge.py](./scripts/auto-merge.py), [tag-release.py](./scripts/tag-release.py), [deploy.py](./scripts/deploy.py)
- Workflows & Templates: [git-workflow.md](./references/git-workflow.md), [release-management.md](./references/release-management.md), [pr-template.md](./assets/templates/pr-template.md), [release-notes.md](./assets/templates/release-notes.md)
