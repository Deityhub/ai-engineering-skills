# Review and Validation Skill

Independent critic/verifier for implementations, diffs, specifications, documentation, and releases.

## Quick Start

```bash
load_skill("review-validation")
python3 scripts/preflight-pr.py --root . --format markdown
python3 scripts/verify-docs.py --root . --format markdown
```

## Scripts

```bash
# Detect documented script and flag drift
python3 scripts/verify-docs.py --root . --format json

# Execute an allowlisted command list
python3 scripts/verify-commands.py --file commands.txt --dry-run
python3 scripts/verify-commands.py --file commands.txt --timeout 120

# Trace acceptance criteria to changed files
python3 scripts/check-acceptance.py --requirements requirements.md --diff <(git diff)

# Run repository preflight
python3 scripts/preflight-pr.py --root . --format markdown

# Generate severity-grouped review feedback with per-finding fix prompts
python3 scripts/triage-findings.py --findings findings.json --report feedback.md

# Validate user fix/ignore/defer decisions and recommend a verdict
python3 scripts/triage-findings.py --findings findings.json --decisions decisions.json --report feedback.md
```

## File Structure

```text
review-validation/
├── SKILL.md
├── universal-prompt.md
├── README.md
├── PORTABILITY.md
├── LICENSE.txt
├── references/
├── scripts/
└── evals/
```

## Requirements

Python 3.10+, optional git.
