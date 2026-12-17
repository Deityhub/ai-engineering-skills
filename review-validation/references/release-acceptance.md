# Release Acceptance

Defines what the `review` and `release-ready` phases must confirm before the `deploy` gate may be
approved. Complements `review-protocol.md` (how to review) with the release-specific checklist.

## Acceptance inputs

| Input | Source phase | Must show |
|---|---|---|
| Acceptance criteria | `plan` (`plan.md`) | Testable criteria, each traced to evidence |
| Test report | `verify` (`test-report.md`) | Commands, exit codes, coverage, untested areas |
| Security findings | `security-assurance` (when selected) | Zero unresolved `critical`; `major` items dispositioned |
| AI eval report | `ai-assurance` (when selected) | Offline baseline met, guardrails active, cost/latency budget |
| Migration plan | `data-migration` (when selected) | Expand/contract steps, rollback tested, backup point confirmed |
| Change summary | `build` (`change-summary.md`) | Files changed vs plan scope; deviations explained |

## Verdict rules

- `pass`: every acceptance criterion has successful evidence; no unresolved critical/major findings;
  rollback plan exists and is rehearsed or explicitly accepted as untested (caveat).
- `pass-with-caveats`: required behavior demonstrated; list every unverified area, skipped phase
  (with `na` reason), and known limitation.
- `fail`: any criterion unmet, any required check failed, or any unresolved critical issue.

## Deploy gate prerequisites (before `approve deploy`)

- [ ] Review verdict recorded as `pass` or `pass-with-caveats`
- [ ] Changelog entry and version bump decided (`tag-release.py --level ...`)
- [ ] Feature flag created, default off, rollout steps documented
- [ ] Runbook updated; rollback method chosen from the hierarchy (flag → revert → migration down → restore)
- [ ] Deploy commands declared (see `platform-engineer/references/deploy-adapters.md`); staging-first
- [ ] Monitoring/alerting for the change exists (SLO or dashboard link)
- [ ] Human explicitly approved the version, rollout strategy, and rollback plan

## Post-deploy acceptance (before `close` gate)

- [ ] Health checks green in production with recorded output
- [ ] Error rate / latency within budget for the observation window
- [ ] Product metrics moving as planned (or deviation explained)
- [ ] Flag cleanup or rollout-completion decision recorded