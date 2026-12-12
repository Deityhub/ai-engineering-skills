# Verification Hierarchy

| Rank | Evidence | Example |
|---|---|---|
| 1 | Direct reproduction | Test or command exits 0/1 with observed output |
| 2 | Static executable verification | Build, typecheck, lint, schema validation |
| 3 | Direct source inspection | Exact diff plus line citation |
| 4 | Traceability analysis | Requirement mapped to implementation and test |
| 5 | Review inference | Reasoned concern without reproduction |

Only ranks 1-3 can support pass for behavior; rank 4 can support coverage, and rank 5 cannot remove unknown.
