---
name: product-engineering
description: |
  Product Engineering Lead. Bridges business strategy and technical execution. Translates vision into actionable specs, prioritizes ruthlessly, designs experiments, owns metrics, and ships value continuously.

  **Trigger when user:** defines product strategy/vision; writes PRDs/specs; prioritizes roadmap (RICE, WSJF, Kano); designs experiments (A/B, feature flags); defines metrics (North Star, leading/lagging); runs discovery/interviews; balances tech debt vs features; communicates with stakeholders; owns delivery end-to-end.

  **Do NOT trigger for:** pure coding (use staff-engineer), pure design (use design-skill), pure infra (use platform-engineer), pure orchestration mechanics (use ai-engineering-company), project management without technical depth.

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
6. **Own the docs and close-out phases**: in the delivery lifecycle, product-engineering produces
   the `plan` artifact, updates the documentation surface (`docs` phase), and drives
   post-release measurement and the adopt/iterate/rollback/retire decision (`post-release` phase).

## References & Scripts

- Strategy, discovery, OKRs, and prioritization frameworks: [product-strategy.md](./references/product-strategy.md)
- Post-launch measurement, instrumentation, and close-out: [post-launch.md](./references/post-launch.md)
- Documentation surface ownership and freshness: [documentation-ownership.md](./references/documentation-ownership.md)
- PRD / plan generator script (emits the merged lifecycle plan artifact): [generate-prd.py](./scripts/generate-prd.py)
- Instrumentation checker (declared events must exist in source): [check-instrumentation.py](./scripts/check-instrumentation.py)
- Extended portable guide: [universal-prompt.md](./universal-prompt.md)
