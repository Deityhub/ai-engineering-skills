# AI Engineering Handoff — Conditional Phase Contract

Defines what `ai-engineering` produces for the `ai-assurance` phase of the delivery lifecycle.

## When the phase activates

The root orchestrator selects the `ai` capability when the change involves: prompts or system
contracts, model selection or routing, RAG/retrieval, tool/function calling, structured-output
validation, guardrails, or anything that changes model behavior, cost, or latency.

## Required artifact: `eval-report.md`

Minimum content (scaled to risk):

1. **Behavior contract**: what the AI component must do, and the unacceptable failures
   (from `references/llm-eval-harness.md`).
2. **Golden dataset**: frozen cases covering happy path, edge cases, adversarial inputs, and
   abstention; version noted.
3. **Offline baseline**: scores for quality, groundedness/citation correctness, instruction
   adherence, with model and settings frozen before scoring.
4. **Guardrails**: ingress/egress validation, schema checks, PII/secret screening, fallback
   behavior (`references/guardrails.md`).
5. **Cost & latency budget**: per-request and aggregate estimates vs budget
   (`references/cost-latency.md`); `scripts/estimate-llm-cost.py` output referenced.
6. **Online monitoring plan**: what drift/quality signals will be watched post-deploy and where.

## Handoff rules

- The `verify` phase runs the eval harness as a real command and records its output; the eval
  report links to that evidence.
- A regression against the frozen baseline fails the phase unless the human explicitly accepts the
  trade-off at a gate (recorded as a caveat).
- Tool-calling changes must include permission/allowlist review per `references/tool-calling.md`;
  untrusted tool arguments are a `critical` finding class shared with `security-engineering`.
- Prompt changes are versioned; the report states which prompt version the evidence covers.
- Model/provider swaps re-baseline: old scores are not evidence for the new configuration.