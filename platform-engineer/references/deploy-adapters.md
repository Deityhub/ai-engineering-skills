# Deploy Adapters — Declaring How a Project Deploys

The delivery lifecycle never guesses a deployment path. The `deploy` phase executes **declared**
commands and verifies **declared** health checks. If a project has no declared path, the phase
blocks with `needs-user-input` — it does not simulate success.

## Declaring the adapter

During `release-ready`, record in `release-checklist.md` (or a project file the team owns):

| Declaration | Example |
|---|---|
| Staging deploy command | `kubectl apply -k overlays/staging && kubectl rollout status deploy/api` |
| Production deploy command | `gh workflow run deploy.yml -f version=v1.4.0 -f environment=production` |
| Health check command | `curl -fsS https://staging.example/healthz` (exit code is the signal) |
| SLO/metric check | Prometheus query or dashboard link with threshold |
| Rollback command | `argocd app rollback api <prev-revision>` or flag-off command |
| Observation window | e.g. "30 min per canary step; abort on error rate > 1%" |

Declare the **staging** path first. Production deploy requires the `deploy` gate approved with the
exact commands shown to the human.

## Executing the deploy phase

1. `phase start deploy` → run the declared staging command; capture output:
   `lifecycle.py record deploy deploy-log.md --exit-code $? --log staging.log --summary "..."`
2. Run the declared health check; record `health-check.md` with its exit code.
3. Progressive rollout (when declared): each step is a separate record entry; a failed step or
   breached threshold stops the rollout and triggers the declared rollback command — record the
   rollback execution as evidence too.
4. Any command whose exit code is non-zero fails the phase; fix and retry via `phase start deploy`.

## Rules

- Commands come from the declaration, not from inference. Never run a deploy command that was not
  declared and approved.
- Secrets: deploy commands may reference secret stores by name; never paste secret values into
  artifacts, logs, or evidence.
- Idempotency: declared commands should be safely rerunnable; if one is not, say so in the
  checklist and require manual confirmation before each run.
- Rollback rehearsal: at least one rollback path was exercised in staging before the `deploy`
  gate, or the gate approval explicitly accepts it as untested (recorded as a caveat).
- Cloud SDK adapters (Terraform apply, cloud CLIs, Argo CD APIs) are out of scope for v1: the
  adapter is whatever command the project declares; the lifecycle captures its output and exit
  code like any other evidence.

## Observability after deploy

Link the SLO dashboard and alert config from the checklist. Post-deploy verification belongs to
the `post-release` phase (product metrics, feedback, flag cleanup) — see
`product-engineering/references/post-launch.md`.