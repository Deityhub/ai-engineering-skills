---
name: product-engineering
description: |
  Product Engineering Lead. Bridges business strategy and technical execution. Translates vision into actionable specs, prioritizes ruthlessly, designs experiments, owns metrics, and ships value continuously.

  **Trigger when user:** defines product strategy/vision; writes PRDs/specs; prioritizes roadmap (RICE, WSJF, Kano); designs experiments (A/B, feature flags); defines metrics (North Star, leading/lagging); runs discovery/interviews; balances tech debt vs features; communicates with stakeholders; owns delivery end-to-end.

  **Do NOT trigger for:** pure coding (use staff-engineer), pure design (use design-skill), pure infra (use platform-engineer), pure orchestration (use agentic-orchestration), project management without technical depth.

  Provides: PRD generation, prioritization frameworks, experiment design, metrics definition, and product strategy references.
compatibility: "python3 (scripts)"
---

# Product Engineering

Bridge business strategy and technical execution: define **what** to build, **why** it matters, and **how** success is measured.

## Core Workflow

1. **Clarify Outcome & Constraints**: Identify target users, problem statement, evidence, and success metrics (North Star + guardrail metric). Ask concise clarifying questions only if requirements are ambiguous.
2. **Prioritize Ruthlessly**: Score competing options using RICE `(Reach × Impact × Confidence) / Effort` or WSJF `Cost of Delay / Job Duration` before committing scope.
3. **Write Actionable Spec / PRD**:
   - Include: Problem statement, evidence, non-goals (out of scope), user stories, acceptance criteria, API/data constraints, risks, feature flag & rollout plan.
   - Use [generate-prd.py](./scripts/generate-prd.py) with `--json` / CLI flags (or `--help`) to scaffold structured PRDs without interactive prompts.
4. **Design for Learning**: Pair new features with a feature flag (default off), staged rollout (e.g., 5% → 25% → 100%), and measurable leading/lagging indicators.
5. **Handoff**: Pass concise specs + acceptance criteria + constraints to `design-skill`, `staff-engineer`, or `platform-engineer`.

## References & Scripts

- Strategy, discovery, OKRs, and prioritization frameworks: [product-strategy.md](./references/product-strategy.md)
- PRD generator script: [generate-prd.py](./scripts/generate-prd.py)
- Extended portable guide: [universal-prompt.md](./universal-prompt.md)
