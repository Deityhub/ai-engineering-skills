# Plan: {{FEATURE_NAME}}

> Single plan artifact for the delivery lifecycle (replaces separate PRD and feature-plan
> documents). Produced in the `plan` phase by `product-engineering`; approved at the `plan`
> gate before implementation starts. Generate a scaffold with
> `product-engineering/scripts/generate-prd.py`.

## 1. Problem & Evidence

- **Problem**:
- **Evidence** (data, quotes, links):
- **Assumptions**:
- **Non-goals** (out of scope):

## 2. Success Metrics

- **Primary**: {{METRIC}} from {{BASELINE}} to {{TARGET}} by {{DATE}}
- **Secondary**:
- **Guardrail** (must not degrade):

## 3. Solution & Scope

- **Proposed solution**:
- **In scope**:
- **Out of scope**:
- **User stories**:

## 4. Technical Approach

- **Approach summary**:
- **Architecture decisions**: (link ADRs; create via `staff-engineer/scripts/generate-adr.py`)
- **API contracts**:
- **Data model / migration**: (if schema changes, the `data-migration` phase applies)
- **AI components**: (if prompts/models/RAG/tools, the `ai-assurance` phase applies)
- **Security surface**: (if auth/sensitive data/public exposure, the `security-assurance` phase applies)

## 5. Acceptance Criteria

Each criterion must be testable and traceable in the `verify` and `review` phases.

1.
2.
3.

## 6. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
|      |            |        |            |

## 7. Test Strategy

- **Unit**:
- **Integration**:
- **Contract**:
- **E2E / critical journeys**:
- **Accessibility / visual**:
- **Performance / load**:
- **Coverage target**:

## 8. Feature Flag & Rollout

- **Flag**: `{{flag-name}}` (default: **off**)
- **Rollout**: internal → beta ({{BETA_PERCENT}}%) → progressive → full
- **Targeting**:

## 9. Rollback Plan

1. Feature flag off (instant)
2. `git revert <merge-sha>` + redeploy
3. Migration down + code revert (if schema changed)
4. Backup restore + code rollback (last resort)

Verification after rollback: error rates, latency, and business metrics return to baseline.

## 10. Milestones & Dependencies

| Milestone | Target | Criteria |
|-----------|--------|----------|
| Plan approved | | Gate `plan` approved |
| Build complete | | `build` phase verified |
| Review passed | | Verdict `pass` or `pass-with-caveats` |
| Released | | `deploy` verified + health checks green |

- **External dependencies**:
- **Owner**:
- **Effort estimate**:

## 11. Documentation & Post-Launch

- **Docs to update**: (setup / API / user guide / migration / known issues)
- **Instrumentation**: (events to add; verify with `product-engineering/scripts/check-instrumentation.py`)
- **Success review date**:
- **Retire/iterate decision criteria**: