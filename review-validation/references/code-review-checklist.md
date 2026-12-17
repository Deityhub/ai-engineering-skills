# In-Depth Code Review Checklist

Work through every category for every changed file during the `review` phase. Acceptance-criteria
tracing (review-protocol.md) tells you whether the code does what was asked; this checklist tells
you whether it does it *well*. Every concern becomes a structured finding (see
`review-feedback.md` for the schema) — do not leave review output as prose paragraphs.

Severity guidance:

| Severity | Meaning | Examples |
|---|---|---|
| `critical` | Blocks the verdict: correctness, security, or data-loss defect | Wrong logic path, injection, race that corrupts state, broken error handling on a critical path |
| `major` | Should fix before merge; may ship only as an explicit, recorded caveat | Missing edge-case handling, leak, O(n²) on a hot path, misleading API contract |
| `minor` | Fix if cheap; ignore with reason otherwise | Naming, small duplication, weak test assertions |
| `nit` | Optional polish | Style preferences not enforced by tooling |

Rule: severity reflects **impact if shipped**, not effort to fix or how clever the catch was.

## 1. Correctness & logic

- [ ] Does each code path compute the intended result? Trace at least one happy path and one
      failure path end-to-end through the changed code.
- [ ] Edge cases: empty/null/zero, boundaries (off-by-one, inclusive vs exclusive), unicode,
      huge inputs, negative values, missing keys/fields.
- [ ] Error paths: does every failure mode produce a correct, observable outcome (error raised,
      returned, or logged) — never a silent swallow, never a crash on a path the caller expects
      to survive?
- [ ] Are invariants maintained across all paths (preconditions, postconditions, type contracts)?
- [ ] Does the change alter behavior for callers that were not part of the request (scope creep
      in the diff)?

## 2. Control flow & structure

- [ ] Is the flow readable without mental stack-unwinding? Flag deep nesting, flag-heavy code,
      and boolean traps that should be data structures or early returns.
- [ ] Single responsibility: does each function/class/module do one thing? Flag god objects and
      functions that mix policy with mechanics.
- [ ] Duplication: is the same logic expressed in two places that will drift? (Three similar
      lines are fine; two similar *algorithms* are not.)
- [ ] Dead code, commented-out blocks, unused imports/parameters/flags introduced by the change.
- [ ] Does the structure match the codebase's existing patterns, or invent a new one silently?

## 3. Data, state & contracts

- [ ] Are types/shapes consistent at every boundary (API in/out, DB, queue, config)? Validate at
      the edge, trust internally.
- [ ] Mutation discipline: is shared state mutated where a copy or return-new was intended?
- [ ] Serialization: round-trip safety (parse → emit → parse), encoding, timezone, locale.
- [ ] Contract changes are additive or explicitly breaking (and documented in the change
      summary / migration plan).

## 4. Concurrency & lifecycle

- [ ] Shared mutable state across threads/requests/tasks: where is the lock, and is it held
      correctly (no check-then-act races)?
- [ ] Time-of-check vs time-of-use; retry loops that amplify load; unbounded growth (lists,
      caches, connections, subscriptions).
- [ ] Resource lifecycle: files, sockets, transactions, and locks released on every path
      including exceptions.

## 5. Security basics (deep dive → security-engineering)

- [ ] Untrusted input reaches a sink (query, shell, path, HTML, deserializer) without validation?
- [ ] Secrets, tokens, or PII in code, logs, error messages, or artifacts?
- [ ] AuthN/AuthZ checks present on every new entry point; default-deny.
- [ ] Dependency additions: needed, pinned, license-compatible? (Supply chain → security-engineering.)

## 6. Performance (hot paths only)

- [ ] N+1 queries, repeated recomputation inside loops, unbounded allocations on request paths.
- [ ] Caching where the data is stable, with an invalidation story.
- [ ] No premature optimization: flag only measurable-pattern issues, with the pattern named.

## 7. Tests

- [ ] Do the tests assert *behavior* (outputs, state changes, observable effects) rather than
      implementation internals or mere invocation?
- [ ] Are the new edge cases from §1 actually covered? A test that cannot fail is a finding.
- [ ] Flakiness risk: sleeps, ordering dependence, real network/time, shared fixtures.

## 8. Readability & maintainability

- [ ] Names say what things are and do; no abbreviations that need a translation table.
- [ ] Comments explain *why*, not *what*; no commented-out code; no stale comments left behind.
- [ ] Would the next maintainer understand this change in six months without the author?

## What this checklist does NOT cover

- **Syntax and style**: run the project's linter/formatter/typechecker (they are the source of
  truth); hand-reviewing formatting is a waste of review budget. A linter failure not caught by
  CI *is* a finding (missing gate).
- **Architecture-level concerns** (module boundaries, cycles): `staff-engineer/scripts/analyze-architecture.py`.
- **Deep security analysis**: `security-engineering` (STRIDE, supply chain).
- **Test strategy design**: `test-strategy.md` (that is the `verify` phase's job; here you only
  judge whether the shipped tests are adequate).

## Output

Findings only — with `file:line`, evidence (the command or inspection that produced the concern),
and a concrete `suggested_fix`. "Looks fine" with no findings is a valid outcome, but only after
every category above was actually walked. Record the walk in the review artifact (categories
checked, findings per category, categories skipped and why).