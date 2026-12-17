# Agent Systems — Building Multi-Agent Applications

Reference for when the *product* being built is a multi-agent system (LangGraph, AutoGen, CrewAI,
Antigravity workflows, or custom orchestrators). This is engineering guidance for user-facing
agent software; it is distinct from the internal delivery orchestration in
`orchestration-patterns.md` and `scripts/lifecycle.py`.

> **Note:** `ai-engineering` owns LLM application behavior (prompts, RAG, tool calling,
> guardrails, evals). This document covers the *architecture and coordination* layer of agent
> systems; pair it with `ai-engineering/references/handoff.md` for the assurance phase.

## Design principles

1. **Decompose before delegating**: model the workflow as a DAG of single-responsibility nodes
   with explicit inputs, outputs, dependencies, retry/timeout policies. Nodes that share no
   dependencies run in parallel.
2. **Contracts at every boundary**: each node declares input/output schemas; validate before
   execution and after. Garbage in, garbage out is a schema problem, not a prompt problem.
3. **Never pass unvalidated output downstream**: every node output passes schema validation,
   policy checks, and (for high-stakes nodes) a critic.
4. **Humans at irreversible edges**: plan approval, production actions, and spend commits are
   checkpoints with timeout policies (auto-reject or escalate), not afterthoughts.
5. **Compress context on handoffs**: pass decisions, constraints, findings, and file paths —
   never raw transcripts. Use `scripts/compress-context.py` (≤3,000 tokens per brief).
6. **Trace everything**: emit per-node events (task id, node, model, tokens, duration, validation
   results, decision) so failures are debuggable and costs are attributable.

## Coordination patterns

| Pattern | Shape | Use when |
|---|---|---|
| Fan-out/fan-in | N independent nodes → one synthesis | Parallel reviews, multi-source research |
| Pipeline | Linear chain | Staged transformation with clear contracts |
| Scatter-gather | Dynamic shard → merge | Variable input size, batch processing |
| Supervisor loop | Router → worker → validator → retry | Open-ended tasks with quality bars |
| Debate/consensus | Proposal → critic → revised proposal | High-stakes decisions, red-teaming |

## Reliability rules

- **Bounded retries**: max attempts + exponential backoff + escalation; unbounded retries hide
  persistent failures.
- **Idempotent nodes**: same input + same checkpoint → same output; enables replay from any node.
- **Timeouts everywhere**: every node, every tool call, every human checkpoint.
- **Budget ceilings**: token/cost caps per task and per workflow; exceed → pause, not overrun.
- **Anti-patterns**: god agents, implicit shared state, silent failures, checkpoints that only
  inform (never block), consensus without veto rules for safety-critical domains.

## Evaluating agent systems

Treat the workflow as an AI system: freeze a golden set of end-to-end tasks, score task
completion quality, cost, and latency together, and regression-test prompt/model changes on the
same frozen cases. Hand off to `ai-engineering` for eval harness design and guardrails.

## Mapping to this repository

| Concern | Use |
|---|---|
| Internal delivery runs | `scripts/lifecycle.py` + `assets/registry.json` |
| Command-backed parallel DAGs | `scripts/run-dag.py` (state, resume, checkpoints) |
| Weighted decisions with vetoes | `scripts/consensus.py` |
| Human checkpoints with timeouts | `scripts/checkpoint.py` |
| Node DAG schema examples | `orchestration-patterns.md` |
| LLM behavior, evals, guardrails | `ai-engineering` skill |