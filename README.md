# EDXSO fictional studio demo

A Python API, PostgreSQL credit ledger and separate Redis/RQ workers demonstrate authenticated background generation, safe retries, private job ownership and observable operations. Generation is a 30-second simulation: no real video, paid AI provider or customer data is connected.

## Run in the browser without building on your laptop

Use a GitHub Codespace for this public assignment repository. Keep forwarded ports private. GitHub's included quota is finite; without a valid payment method GitHub blocks additional use after quota exhaustion. No Render services have been provisioned by this project.

In the **Codespaces cloud terminal**, not a laptop terminal:

~~~bash
bash scripts/Start-Cloud.sh browser
~~~

The helper enables the continuous real-browser monitoring overlay. For the smaller HTTP/configuration-only mode, run bash scripts/Start-Cloud.sh basic. The initializer creates new ignored cloud-only secrets, preserves existing values and sets permissions for non-root Compose services. It runs only in GitHub Codespaces or GitHub Actions. GitHub's default dev container is used; the earlier custom container configuration was removed after a recovery-mode failure.

Open forwarded port **8080** for the app. Register a fictional account with a demo-only password. Local Windows accounts and database contents were not migrated to the Codespace.

| Forwarded port | Purpose |
| --- | --- |
| 8080 | User interface and rate-limited gateway |
| 3000 | Grafana viewer dashboard |
| 9090 | Prometheus operator interface |
| 8000 | API/debug explorer; bypasses gateway controls |

For Grafana choose Dashboards → EDXSO → EDXSO – Local reliability and security. The Monitoring button constructs the corresponding port-3000 Codespaces hostname. All ports must remain private. This is a development/demo environment, not an always-on public hosting service.

When finished, stop the Codespace through GitHub. Closing the browser tab alone is not a reliable shutdown procedure. Stopped Codespaces still consume storage quota.

## One generation

1. A new fictional wallet has 10 credits.
2. Generate returns HTTP 202 and reserves one credit while a separate worker runs.
3. Success settles the job and charges one credit atomically.
4. Failure releases the reservation without deducting balance.
5. Repeating the same idempotency key and input returns the same job. Changed input under that key is rejected.
6. Status and downloadable fictional JSON results require the owning user's valid session.

Tokens live in browser memory and are cleared by page refresh. Sign in again afterward; account and wallet data remain in PostgreSQL.

## Services and trust

Compose starts API, worker, dispatcher, one-shot migration, PostgreSQL, Redis, Nginx, exporter, Prometheus, Alertmanager and Grafana. Migration must exit with code zero before the application starts.

PostgreSQL is authoritative for credits/jobs. Redis is delivery and heartbeat infrastructure. The API role uses transaction-local owner context and RLS. Trusted worker/reconciliation credentials are separate and table-limited. Authentication uses narrow security-definer functions; privileged migration credentials are not mounted into the API.

Local secret mounts are ignored files, not an encrypted production vault. No passwords, bearer tokens, local environment files or database volumes belong in Git.

## Verification and limitations

The manual cloud journey confirmed successful charging, failure release and replay without an extra charge. Automated workflows perform fresh builds, monitoring queries, session/ownership checks, controlled fault injection, browser journeys, a bounded 50-user comparison and security scans.

**A workflow file is not evidence that its tests passed.** Read the latest Actions run and evidence reports; failed/skipped checks remain incomplete. Each report identifies its tested commit and scope. An isolated CI result does not establish that an existing Codespaces port-forwarding session is reachable.

The fault suite restarts Redis and kills a worker only in its isolated test stack. It accelerates only synthetic fixture lease/queue ages. The load comparison has short observation windows and censored unfinished jobs; it is not a production capacity guarantee.

See [operations](docs/OPERATIONS.md), [credit design](docs/CREDIT_DESIGN.md), [security boundaries](docs/SECURITY.md), [CI policy](docs/CI_SECURITY.md), [findings](docs/FINDINGS.md), [postmortem](docs/POSTMORTEM.md), [current status](docs/STATUS.md) and [AI disclosure](AI_USAGE.md).

For an optional Windows local setup, scripts/Start.ps1 initializes secrets and starts Compose. It is not needed for browser-only Codespaces use.


## Submission guide

- [Four-page incident postmortem](output/pdf/postmortem.pdf)
- [System architecture](output/architecture-preview.png) and [security / attack-surface map](output/attack-surface-preview.png)
- [Live dashboard, alert firing and recovery evidence](evidence/README.md#candidate-captured-monitoring-evidence)
- [Measured load comparison](docs/PERFORMANCE.md) and [chart](output/load-comparison.png)
- [Security findings and before/after retests](docs/FINDINGS.md), [security method and boundaries](docs/SECURITY.md)
- [Executed cloud test evidence](evidence/README.md), [operations and rollback](docs/OPERATIONS.md), [AI disclosure](AI_USAGE.md)

The repository is public for assessment; runtime ports and secrets remain private. The candidate supplied live Codespaces health/dashboard and recovery evidence after applying the cloud helper. The assistant did not gain direct Codespace terminal access. A managed WAF/bot challenge is not implemented; the measured equivalent gateway controls and their limitations are documented rather than presented as full challenge coverage.
