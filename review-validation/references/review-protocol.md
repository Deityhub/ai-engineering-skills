# Review Protocol

## Inputs

Collect the requirement/specification, implementation diff or file list, test plan, and relevant commands.

## Steps

1. Restate the acceptance criteria.
2. Establish baseline and scope.
3. Trace criteria to changed files and executable tests.
4. Reproduce failures or success behavior.
5. Inspect source for correctness and unintended changes.
6. Assign findings by severity and evidence strength.
7. Produce the verdict and unresolved unknowns.

## Independence

The reviewer must not modify the implementation during the review. If it is necessary to rerun or test, it may execute read-only commands and non-destructive tests. Implementation fixes require a separate implementation turn.
