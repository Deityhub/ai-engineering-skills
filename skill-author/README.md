# Skill Author

`skill-author` is the repository's guide for building new skills that share consistent metadata, documentation, scripts, and evals.

## Quick start

1. Read [`SKILL.md`](./SKILL.md) and the [house structure](./references/house-standard.md).
2. Copy the templates from [`assets/templates/`](./assets/templates/).
3. Add portable usage guidance, focused references, and deterministic scripts.
4. Add evals following the [shared schema](./references/eval-schema.md).
5. Run the package validator:

```bash
python3 scripts/validate-skill.py path/to/skill
python3 scripts/validate-skill.py --help
```

The validator uses only Python's standard library. It checks package files, manifest metadata, and required eval keys; it is a structural check, not a complete YAML parser or behavioral test runner.

## Package contents

- `SKILL.md` — native skill manifest and operating instructions.
- `universal-prompt.md` — copyable prompt for clients without native skill loading.
- `README.md` and `PORTABILITY.md` — quick start and client setup.
- `references/` — progressive-disclosure guidance.
- `scripts/` — deterministic Python 3.10+ helpers with no required third-party dependencies.
- `evals/` — YAML cases with explicit inputs, expected outcomes, and success criteria.
- `assets/` — templates and other reusable resources.
- `LICENSE.txt` — MIT license text.

See [`PORTABILITY.md`](./PORTABILITY.md) for installing and adapting a skill outside this repository.
