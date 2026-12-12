---
name: skill-author
description: |
  Create or maintain portable skills that follow this repository's shared structure, metadata, deterministic-script, and evaluation conventions.

  **Trigger when user:** creates a new agent skill; standardizes or restructures an existing skill; adds skill metadata, portable prompts, references, scripts, evals, or templates.

  **Do NOT trigger for:** ordinary application code changes; using an existing skill; product, design, platform, or security work that does not change a skill package.
compatibility: "python3 >=3.10 (scripts), no required third-party packages"
---

# Skill Author

Create portable, consistent skill packages that are easy to discover, use, validate, and maintain.

## Authoring workflow

1. Define the skill's name, scope, trigger boundaries, and expected outcomes before writing its prompt.
2. Follow the [house structure](./references/house-standard.md) and include the required manifest, portable prompt, docs, references, scripts, evals, assets, and license.
3. Keep instructions tool-agnostic where possible. Make host-specific setup optional and explicit.
4. Make scripts deterministic, non-interactive by default, Python 3.10+, and standard-library-only unless an optional dependency is clearly identified.
5. Add eval cases using the [shared schema](./references/eval-schema.md); test observable outcomes instead of restating prompt text.
6. Run `python3 scripts/validate-skill.py path/to/skill` and the skill's documented checks before reporting completion.

## Required package files

- `SKILL.md` — valid YAML frontmatter with `name`, `description`, and `compatibility`.
- `universal-prompt.md` — reusable prompt for clients that do not load native skills.
- `README.md` and `PORTABILITY.md` — usage, contents, portability, and requirements.
- `references/`, `scripts/`, `evals/`, and `assets/` — supporting material for the skill.
- `LICENSE.txt` — the repository's MIT license text.

For templates and rationale, read [house-standard.md](./references/house-standard.md) and [eval-schema.md](./references/eval-schema.md).
