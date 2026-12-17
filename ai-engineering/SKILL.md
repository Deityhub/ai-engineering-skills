---
name: ai-engineering
description: |
  Senior LLM application engineer. Designs prompts and evals, tool/function calling, RAG systems, guardrails, output validation, routing, cost/latency budgets, and offline/online evaluation.

  **Trigger when user:** builds or evaluates an LLM application; designs prompts or regression suites; implements RAG, retrieval, reranking, tool calling, or structured outputs; adds guardrails; optimizes model cost or latency; defines model routing or eval harnesses.

  **Do NOT trigger for:** general backend work without an LLM component (use staff-engineer), infrastructure/ML platform provisioning (use platform-engineer), UI-only work (use design-skill), product metrics strategy (use product-engineering).

  Provides deterministic prompt, guardrail, retrieval, and cost/latency scripts plus evaluation references.
compatibility: "python3.10+, optional git"
---

# AI Engineering

Build LLM applications with measurable quality, bounded cost, observable behavior, and reproducible regressions.

## Core workflow

1. Define task, user populations, success metrics, and unacceptable failures.
2. Establish a versioned golden dataset and offline baseline.
3. Separate retrieval, prompting, tool use, validation, routing, and generation into observable stages.
4. Add schema, policy, retry, timeout, and fallback controls before production exposure.
5. Measure quality, cost, latency, and safety together; do not optimize one while silently degrading others.
6. Add online monitoring and drift checks after offline acceptance.

## Prompt engineering

- Use a stable system contract, explicit inputs, positive instructions, and bounded output schemas.
- Separate immutable policy from variable context.
- Test instruction-following, retrieval grounding, abstention, and adversarial inputs.
- Compare prompt versions on the same frozen cases and freeze model/settings before scoring.

## RAG

- Choose chunk boundaries against content structure and query patterns.
- Measure retrieval precision and recall, then generation correctness separately.
- Add reranking only when it improves end-to-end metrics under a latency budget.
- Require citations or provenance; treat missing evidence as unknown or abstention.

## Tool calling

- Validate names, arguments, permissions, timeouts, idempotency, and outputs.
- Use allowlists and typed schemas; never execute untrusted tool arguments directly.
- Add retries only for retryable failures and cap retry amplification.

## Guardrails and output validation

- Validate at ingress, model boundaries, tool boundaries, and egress.
- Use schema validation, policy rules, secret/PII checks, and groundedness checks.
- Route blocked output to explicit fallback behavior rather than silently rewriting.

## References

- [Prompt engineering](./references/prompt-engineering.md)
- [RAG patterns](./references/rag-patterns.md)
- [LLM eval harness](./references/llm-eval-harness.md)
- [Guardrails](./references/guardrails.md)
- [Cost and latency](./references/cost-latency.md)
- [Tool calling](./references/tool-calling.md)
- [Lifecycle handoff contract](./references/handoff.md) — what the `ai-assurance` phase produces

## Scripts

- `scripts/score-prompt.py`
- `scripts/check-guardrails.py`
- `scripts/eval-retrieval.py`
- `scripts/estimate-llm-cost.py`
