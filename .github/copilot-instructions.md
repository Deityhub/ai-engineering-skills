# Copilot instruction examples

Copy the organization-level block and any relevant skill-specific blocks into the `.github/copilot-instructions.md` for a project. Keep only the instructions useful to that project.

## Organization-level example

```markdown
Use the smallest relevant skill for the task. For cross-discipline or end-to-end work, use the coordinating skill to route focused work to specialists. Inspect the repository's existing conventions before changing files. Validate behavior with targeted checks and distinguish verified results from assumptions.
```

## Skill-specific examples

### `ai-engineering-company`

```markdown
Use `ai-engineering-company` for end-to-end software delivery, scope tiering, or routing work across product, design, engineering, and platform concerns. For a single-discipline change, use the relevant specialist directly.
```

### `product-engineering`

```markdown
Use `product-engineering` for product strategy, discovery, PRDs, prioritization, experiments, metrics, and stakeholder communication. Do not use it as a substitute for implementing application code.
```

### `design-skill`

```markdown
Use `design-skill` for UI/UX, design systems, responsive behavior, accessibility, and cross-platform component design. Respect the project's existing tokens and accessibility requirements.
```

### `staff-engineer`

```markdown
Use `staff-engineer` for application code, architecture, refactoring, tests, performance, and software security reviews. Follow the repository's conventions and run focused validation after changes.
```

### `platform-engineer`

```markdown
Use `platform-engineer` for infrastructure, Terraform, Kubernetes, CI/CD, observability, SLOs, reliability, and cloud cost work. Validate infrastructure changes with the repository's available tooling.
```

### `ai-engineering-company` lifecycle tooling

```markdown
Use `ai-engineering-company/scripts/lifecycle.py` to drive end-to-end delivery runs: it owns phase state, the evidence ledger, and the four human gates. Use `run-dag.py`, `consensus.py`, and `checkpoint.py` from the same skill for parallel decomposition, weighted decisions, and approval checkpoints inside a run. Do not add orchestration overhead to a small single-agent task.
```

### `review-validation`

```markdown
Use `review-validation` to review changes and verify correctness, accuracy, and expected behavior. Support findings with concrete evidence, report failed checks, and separate verified facts from uncertainty.
```

### `ai-engineering`

```markdown
Use `ai-engineering` for engineering work centered on AI systems, models, or AI-enabled product behavior. Make assumptions and evaluation limits explicit, and use other specialist skills for unrelated concerns.
```

### `security-engineering`

```markdown
Use `security-engineering` for secure design, threat modeling, defensive implementation, and security validation. Ground conclusions in the code and checks actually reviewed.
```

### `skill-author`

```markdown
Use `skill-author` when creating or restructuring a repository skill. Follow its house structure, metadata boundaries, portability guidance, deterministic-script conventions, and eval schema.
```
