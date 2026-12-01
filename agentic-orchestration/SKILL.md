---
name: agentic-orchestration
description: |
  Agentic Orchestration Engineer. Designs multi-agent systems that decompose tasks, coordinate execution, validate outputs, achieve consensus with human-in-the-loop checkpoints.

  **Trigger when user:** builds agent workflows (LangGraph, AutoGen, CrewAI, Antigravity workflows); needs task decomposition/planning; parallel agent execution with validation; consensus protocols (voting, quorum, weighted); context compression for handoffs; human-in-the-loop checkpoints; orchestrates tool use; builds critic/red-team agents.

  **Do NOT trigger for:** single-agent tasks, pure prompt engineering, non-agentic code, UI/UX (design-skill), app code (staff-engineer), infra (platform-engineer).

  Provides: deterministic scripts (task decomposition, consensus, context compression), orchestration patterns, and handoff/DAG/checkpoint templates.
compatibility: "python3 (scripts)"
---

# Agentic Orchestration

Coordinate multi-agent work with clear contracts, parallel execution, compressed handoffs, and human-in-the-loop checkpoints — in any AI client.

## Core Workflow

1. **Decompose Before Delegating**:
   - Break complex work into a DAG of single-responsibility nodes with explicit inputs, outputs, dependencies, and retry/timeout policies.
   - Use [decompose-task.py](./scripts/decompose-task.py) to generate a structured DAG when needed.
2. **Optimize Cost & Model Routing**:
   - Run independent nodes in parallel.
   - Route narrow/deterministic checks (linting, schema/token validation, file scanning) to fast, low-cost models; reserve stronger reasoning models for architecture, security, and synthesis.
3. **Compress Context on Handoffs**:
   - Keep handoff briefs ≤3,000 tokens (decisions, constraints, critical/major findings, file paths — never raw transcripts).
   - Use [compress-context.py](./scripts/compress-context.py) or follow [handoff-template.md](./assets/templates/handoff-template.md).
4. **Validate & Reach Consensus**:
   - Never pass unvalidated output downstream. Apply schema + critic checks.
   - For high-stakes multi-agent reviews, compute weighted consensus (e.g., Security 30%, Architecture 30%, Performance 20%, Testing 20%) via [consensus.py](./scripts/consensus.py).
5. **Enforce Human Checkpoints**:
   - Pause for explicit human approval on irreversible actions (plans, commits, PRs, deployments) using [checkpoint-template.md](./assets/templates/checkpoint-template.md).

## References, Scripts & Templates

- Patterns: [orchestration-patterns.md](./references/orchestration-patterns.md)
- Scripts: [decompose-task.py](./scripts/decompose-task.py), [compress-context.py](./scripts/compress-context.py), [consensus.py](./scripts/consensus.py)
- Templates: [agent-spec.yaml](./assets/templates/agent-spec.yaml), [dag-template.json](./assets/templates/dag-template.json), [handoff-template.md](./assets/templates/handoff-template.md), [checkpoint-template.md](./assets/templates/checkpoint-template.md)
