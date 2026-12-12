# Evaluation Case Schema

Each eval is a YAML file with these required top-level fields:

| Field | Purpose |
|---|---|
| `name` | Stable kebab-case identifier, normally matching the filename stem |
| `description` | Short statement of the behavior being evaluated |
| `category` | Evaluation area, such as correctness, security, or documentation |
| `priority` | Relative importance: `low`, `medium`, `high`, or `critical` |
| `input` | The request, fixture, or structured context given to the skill |
| `expected` | Observable properties of a successful result |
| `success_criteria` | One or more checks that determine whether the expected result was achieved |

`harness` is optional and identifies a command or runner that can execute the case. Keep it as a string or a structured value understood by the project's eval runner.

## Example

```yaml
name: review-evidence
description: "Check that review findings include verifiable evidence"
category: review
priority: high

input:
  change: "A patch with one introduced null dereference"

expected:
  finding_includes_location: true
  finding_explains_impact: true

success_criteria:
  - finding_is_actionable: true
  - claims_are_supported_by_patch: true

harness: "python3 scripts/run-evals.py review-evidence"
```

Evals should cover realistic requests and measurable outcomes. Avoid checks that only require repeating a phrase from the prompt.
