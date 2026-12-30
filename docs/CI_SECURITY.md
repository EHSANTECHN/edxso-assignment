# Cloud verification and release policy

Functional and quality GitHub Actions workflows run on relevant pull requests or manual dispatch. Separate incident/report workflows remain manual. These workflows use standard Ubuntu runners, contents:read permissions, a pinned checkout commit and disabled checkout credential persistence. They have 20/25-minute job limits, no scheduled keepalive, no paid larger runner, no uploaded artifacts and no configured build cache.

Earlier private-repository Actions consumed included account quota. The repository is now public for assessment; no paid runner or plan was added. The account screenshot showed no valid payment method; no payment information or paid resource has been added. Included usage is finite and is not a claim of unlimited free computing.

## Functional and recovery workflow

Cloud monitoring verification builds the source from a fresh checkout and creates ephemeral fictional secrets. It waits for service readiness, including a separate Grafana HTTP/database readiness check, then evaluates all dashboard queries through both Prometheus and Grafana.

It exercises session expiry/revocation, role/table permissions, worker discovery recovery, job ownership, transactional credit/idempotency behavior, Redis recovery, killed-worker recovery and application-security/alert-delivery assertions. Fault tests pause the unrelated synthetic probe while manipulating their fixture queue. A running fixture must be observed before killing its worker.

Failure in any required step fails the job. Diagnostics and cleanup run afterward. A skipped downstream test has not passed. Test JSON is printed into logs/job summaries so an explicit tested source revision remains available.

## Browser, load and scanning workflow

A real preinstalled Chrome is driven by pinned Playwright. It checks UI registration/login, successful and failed generation, replay, refresh/login persistence and monitoring-link construction for both localhost and a routed Codespaces hostname fixture.

The Locust comparison uses 50 users with one fictional generation each. One worker is compared with three workers for separate short windows. Auth setup is excluded from request latency. Endpoint acceptance/polling statistics and completed-only job latency are separate. Unfinished fixture jobs are censored at the deadline, then reconciled with deliberately accelerated fixture ages. A single short comparison is not a sustained production benchmark.

Scans and gates:

| Check | Gate | Evidence limitations |
| --- | --- | --- |
| pip-audit 2.10.1 | Fail on an advisory in the pinned Python lock, or an incomplete strict audit | Advisory database coverage and scan timestamp matter |
| Gitleaks v8.30.1 | Fail on detected repository-history secrets; redact output | A clean result does not prove absence of every possible credential |
| Trivy 0.77.0 | Fail on fixable HIGH/CRITICAL findings in the built app image | Current command filters by severity and ignores unfixed findings; it is not a complete all-severity inventory |

The scanner image tags are versioned but not digest-pinned yet; record resolved versions and review supply-chain provenance before production. The application base is now digest-pinned; other service and browser-probe tags remain a reproducibility limitation. The app-image Trivy gate does not cover all third-party service/browser images. Python dependencies are version-locked but do not yet use a hash-verified wheel lock.

## Release decision

There is no automatic production deployment or billing-resource creation step. The owner must review passing required tests, scan results, unresolved findings, schema/image compatibility and rollback readiness before release. Branch-protection enforcement has not been configured; a passing manual workflow is evidence, not a claim that GitHub forbids every unreviewed push.

Do not suppress an entire scanner or globally ignore findings to obtain a green badge. Fix the affected dependency/image/code, rerun the relevant check and record any narrowly scoped, time-bound exception with its rationale and owner.

The ephemeral runner stack is stopped at the end. Existing Codespaces and their database are outside those isolated tests and are not restarted or erased by these workflows.
