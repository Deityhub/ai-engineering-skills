# Skill House Standard

## Delivery catalog

This repository ships a 7-skill delivery catalog orchestrated by `ai-engineering-company`:
product-engineering, design-skill, staff-engineer, security-engineering, ai-engineering,
review-validation, plus the root orchestrator itself. `skill-author` is repo-internal: it is used
to maintain this repository and is never routed by the delivery lifecycle.

Every delivery skill that participates in a lifecycle phase must:

1. Register its phase in `ai-engineering-company/assets/registry.json` (owning skill, required
   artifacts, gate, guidance references) — the registry is the single source of truth for phase
   order and artifacts.
2. Emit artifacts and verdicts per `ai-engineering-company/references/handoff-contract.md`
   (evidence rules, severity vocabulary, `pass` / `pass-with-caveats` / `fail`).
3. Share cross-cutting tooling from the root skill (e.g. the canonical
   `ai-engineering-company/scripts/compress-context.py`) instead of maintaining private copies.

## Canonical package layout

```text
<skill-name>/
├── SKILL.md
├── universal-prompt.md
├── README.md
├── PORTABILITY.md
├── LICENSE.txt
├── references/
├── scripts/
├── evals/
└── assets/
```

Use kebab-case for the directory and frontmatter `name`. Keep the `skills/<skill-name>` discovery index aligned with the canonical package directory when publishing this repository.

## Manifest

`SKILL.md` starts with YAML frontmatter that includes:

```yaml
---
name: example-skill
description: |
  A concise statement of purpose.

  **Trigger when user:** gives the situations where the skill applies.

  **Do NOT trigger for:** gives clear non-goals and routing boundaries.
compatibility: "python3 >=3.10 (scripts)"
---
```

Descriptions should help an agent choose the skill and should name the work it handles, not just list features.

## Instruction and documentation files

- `SKILL.md` is the concise native entrypoint; link to detailed references rather than duplicating them.
- `universal-prompt.md` must be usable without repository-specific tool integrations.
- `README.md` provides a quick start, contents, commands, requirements, and contribution guidance.
- `PORTABILITY.md` explains clients, installation, dependencies, and any reduced functionality.
- `references/` contains detailed subject guidance loaded only when relevant.
- `assets/` contains reusable templates, schemas, or examples.

## Script conventions

Scripts target Python 3.10+, use `argparse`, and have no required external dependencies. Prefer explicit input/output paths, stable ordering, deterministic results, and actionable errors. Avoid prompting or modifying user data unless the command is explicit about that behavior.

## Licensing

Include `LICENSE.txt` with the repository's MIT license text. Do not introduce a different license without maintainer approval.
