# Assignment implementation plan

All users, content, credits and incidents in this demo are fictional. No testing against EDXSO or third-party production services.

## Checkpoint 1 - foundation (current)

- FastAPI + PostgreSQL + Redis with Docker Compose.
- Separate database account and ignored local secrets.
- Liveness/readiness and JSON request IDs.
- Run positive and dependency-failure smoke checks; record actual results under evidence/.

## Checkpoint 2 - one complete generation journey

- Add a separate RQ worker using the same application image.
- Add synthetic users and login; store password hashes, never plain passwords.
- POST /api/generate: validate input, authenticate, reserve credit and record an idempotency key; return HTTP 202 plus job ID.
- Dispatch transactionally recorded work to Redis; reconcile database/queue mismatches after a crash.
- Worker sleeps 30 seconds by default. Job state and credit settlement must be transactional and idempotent.
- GET /api/jobs/{id}: ownership checks; predictable queued/running/succeeded/failed states.
- Release reservations after terminal failure; reconcile stale jobs. Test duplicate requests, retries, enqueue failure and worker crash.

## Checkpoint 3 - application, database and edge security

- Test user A versus user B isolation and unprivileged versus administrative actions.
- Restrict table privileges; use and test PostgreSQL RLS with a safe per-transaction user context where appropriate.
- Add a reverse proxy with explicit API rate limits and request restrictions; distinguish those controls from a managed WAF/bot challenge system.
- Inspect frontend bundles and the network surface for unnecessary secrets/configuration/implementation leakage.
- Run a controlled scraping test on fictional local content only.
- Track findings, owners, severity, evidence and retest results; capture before/after evidence for at least two fixes.

## Checkpoint 4 - monitoring and incident detection

- Dashboard: request rate, error rate, latency, queue length, job failure rate and worker heartbeat.
- At least three operational alerts and two security alerts with actions.
- A browser-level synthetic Generate test that detects the fictional frontend localhost-URL incident within five minutes. API-only monitoring cannot reliably detect calls sent to the wrong host.
- Capture an actual firing alert and live dashboard screenshot.

## Checkpoint 5 - measured testing and CI

- Locust: 50 concurrent users; distinguish job-acceptance latency from completion latency.
- Keep exact environment, scripts and measured before/after results; no invented benchmark numbers.
- Dependency, secret and container scans; document release-blocking versus warning policy.

## Checkpoint 6 - explain and package

- System architecture and security trust-boundary diagrams.
- Attack-surface/risk visual, findings register and two verified remediations.
- 2-4 page blameless postmortem using the supplied IST timeline and 312 fictional failures; refund/reconciliation plan, corrective owners/priorities.
- Setup, deployment, rollback and incident response runbooks; known limitations.
- AI tool disclosure with tasks and independently verified outcomes.
- Fresh-clone setup check and final public-repository secret review before submission.

## Scoring reminder from the brief

DevOps 20%, application/API security 20%, database security 15%, bot/scraping protection 15%, monitoring/incident response 10%, CI/CD security 10%, visuals/documentation 10%.
