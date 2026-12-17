# Test Strategy — Risk-Based Planning and Execution

Owns the `verify` phase of the delivery lifecycle. Testing guidance for implementation lives in
`staff-engineer/references/testing-patterns.md`; this document defines how the lifecycle plans,
executes, and records test evidence independently of the implementer.

## Planning (before build completes)

1. Derive the test plan from the plan artifact's acceptance criteria — every criterion maps to at
   least one executable check.
2. Classify risk: user-facing flows, data mutations, auth, payments, migrations get the deepest
   coverage; internal utilities get unit coverage only.
3. Choose layers by risk, not by dogma:
   - **Unit**: business logic, edge cases, error paths (≥80% lines on new code).
   - **Integration**: real DB/HTTP/queue interactions via testcontainers or equivalents.
   - **Contract**: service boundaries (Pact or schema-based).
   - **E2E**: critical user journeys only, tagged `@critical`.
   - **Non-functional**: accessibility audit, visual regression, performance budgets, migration
     dry-run — when the change touches those surfaces.
4. Declare flaky-quarantine policy: a test that fails without a code change is quarantined with an
   issue reference, never silently deleted or retried-until-green.

## Execution (verify phase)

1. Run the smallest relevant checks first, then broaden: lint → typecheck → unit → integration →
   targeted E2E.
2. Record every command with its exit code and retained output via
   `ai-engineering-company/scripts/lifecycle.py record verify test-report.md --exit-code N --log ...`.
3. A failing command fails the phase. Do not rerun until green and report only the green run;
   record the fix and the final successful run as separate evidence.
4. Coverage numbers come from the tool's report, not estimation.

## Evidence rules

- Every claim in `test-report.md` cites the command, exit code, and observed output location.
- Untested areas are listed explicitly as `unknown` — they can support `pass-with-caveats`, never
  `pass`.
- The test report states environment (OS, tool versions) when it affects results.

## Release acceptance input

Hand the verified test report to the `review` phase; the review verdict may not be `pass` while
required acceptance criteria lack successful test evidence. See `release-acceptance.md`.