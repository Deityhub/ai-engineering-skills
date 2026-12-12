# Skill Author — Portability Guide

The authoring guidance is plain Markdown and works in any AI coding tool. Copy [`universal-prompt.md`](./universal-prompt.md) into a client's system instructions, or install this package as an Agent Skill.

## Install

From the repository root:

```bash
gh skill install Deityhub/ai-engineering-skills skill-author/SKILL.md
```

For a local clone:

```bash
gh skill install --from-local /path/to/ai-engineering-skills skill-author --agent github-copilot --scope user
```

Without `gh skill`, symlink or copy the `skill-author/` folder into the AI client's documented skills directory.

## Requirements

- Python 3.10+ for the validator.
- No required third-party packages.
- A YAML parser and a compatible eval runner are recommended for complete eval execution; the validator itself only checks required YAML schema keys.

## Adaptation

Use the structure and eval schema as a starting point. Keep the skill's scope and trigger boundaries intact when translating instructions for another client; client-specific integrations should remain optional.
