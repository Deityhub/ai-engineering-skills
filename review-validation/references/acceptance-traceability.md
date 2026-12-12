# Acceptance Traceability

For each criterion, record:

| Field | Meaning |
|---|---|
| Criterion | Exact requirement or measurable acceptance statement |
| Status | covered, partially-covered, uncovered, or unknown |
| Implementation | File and line where behavior is implemented |
| Evidence | Command and observed result |
| Gap | Missing implementation or missing test |

Use `covered` only when both implementation and evidence demonstrate the criterion. Use `partially-covered` for implementation or evidence gaps. Use `uncovered` for no mapping.
