# Cloud-first operation note

For this zero-budget handoff, run commands inside the GitHub Codespaces cloud terminal, not the laptop. After pulling the private repository use bash scripts/Start-Cloud.sh browser (full Chromium monitoring) or basic (smaller HTTP probe). It preserves secret values, selects the matching Compose files and waits for readiness. Keep forwarded ports private and stop unused Codespaces. The existing live session could not be remotely operated with the available API access; CI tests use separate ephemeral stacks.

# Local operations runbook

This is an owned fictional demo. Generation is a 30-second simulation; no paid provider, real video or customer data is connected.

## Start and verify

Use Docker Desktop with its Linux engine running. In the project directory:

~~~powershell
.\scripts\Start.ps1
docker compose ps -a
~~~

The migration service must exit with code 0. Other services should remain running; services with health checks should become healthy. An exited migration is expected only after success. A missing Docker named pipe means the engine is unavailable; it is not an application test failure.

Open the user interface at http://localhost:8080. The gateway applies rate limits and path restrictions. Port 8000 is a local operator/debug API and bypasses gateway controls. Grafana is at http://localhost:3000 and Prometheus at http://localhost:9090. All published ports bind to loopback. Do not expose this stack directly to the Internet.

Check /health/ready through ports 8000 and 8080. Readiness checks SQL connectivity and a Redis PING. It does not prove a worker completes jobs. Check worker heartbeat, oldest queued job, dispatcher heartbeat and a complete synthetic generation separately.

~~~powershell
docker compose logs --tail 30 api worker dispatcher edge exporter
~~~

Logs contain request/job identifiers for correlation. Do not paste passwords, bearer headers, login response bodies or secret files into tickets or evidence.

## Release procedure

1. Record source revision, dependency lock and application image ID. Keep a compatible previous image and back up PostgreSQL before schema changes.
2. Run syntax/configuration checks, security scans, ownership/credit tests and the browser journey in an isolated test stack.
3. Require review of failures and documented risk acceptance; do not call an unavailable scanner a clean scan.
4. Run migrations with ON_ERROR_STOP. This demo re-applies numbered idempotent SQL; it does not have a production migration-history/rollback framework.
5. Build and start services; verify readiness, one successful job, wallet settlement and monitoring.
6. Observe errors, queue age and synthetic results. Preserve evidence before changing an incident configuration.

Do not delete volumes or regenerate existing database passwords during normal recovery.

## Rollback

For the frontend API-base drill, restore the base Compose configuration:

~~~powershell
docker compose -f compose.yaml up -d --no-deps --no-build api
~~~

Check /config.js: the API base must be an empty string, giving same-origin relative API calls. Wait for a new complete successful synthetic journey and alert resolution.

For an application-image rollback, select a recorded image compatible with the current schema. Pause new submissions if needed, drain/observe active work, and deploy that image consistently to API, worker, dispatcher and exporter. Do not automatically downgrade schema or reset volumes. The old credit-verified image predates the RLS schema and is not a safe blind rollback target.

## Alert response

| Alert | First checks and response |
| --- | --- |
| FrontendJourneyFailed | Inspect served config.js and exporter logs; test login/generate through the gateway; revert incorrect frontend configuration and reconcile affected reservations. |
| FrontendProbeStale | Check exporter reachability and probe errors; stale monitoring is not evidence of a healthy user journey. |
| WorkerUnavailable | Check worker logs, Redis and memory pressure. Restore workers, then verify queue age decreases and settlement remains once per job. |
| QueueBacklog | Distinguish unavailable workers from insufficient capacity; inspect oldest durable job and scale only within resource limits. |
| JobFailureRate | Inspect error codes and settlement events. Simulated failure drills can raise this metric; annotate planned tests. |
| RepeatedAuthorizationFailures | Correlate request IDs and edge logs. Check expired tokens versus abusive sources; do not log tokens. |
| AbnormalAPIRequestVolume | Identify authorized load tests versus scraping; inspect 429s and authenticated-content access. |

Alerts are evaluated by Prometheus and routed by Alertmanager to an internal exporter webhook. This is local audit delivery, not external paging. The exporter stores the last 100 notification summaries in Redis. Worker discovery uses a 450-second heartbeat age, so worker-loss detection can exceed five minutes. The separate frontend-configuration probe is the fast path for the supplied localhost-URL incident.

The default small-stack probe checks configuration and makes authenticated HTTP requests. The optional compose.browser.yaml overlay uses real Chromium instead; its isolated incident drill measured 66.9 seconds to firing and 104.73 seconds to successful recovery/resolved delivery. Enable that overlay for continuous UI coverage; see BROWSER_MONITOR.md.

## Fault drills and recovery

Run fault tests only on this local demo. scripts/verify_core.py restarts Redis, kills a worker and accelerates lease/queue age only for its synthetic fixtures. This is deliberate fault injection, not a measurement of natural timeout duration.

After any drill, verify base Compose configuration, all service states, worker discovery, dispatcher heartbeat, unfinished reservations and alert resolution. Preserve old evidence and label new timestamps. Never change a real user's balance to make a test pass.

## Data, secrets and host capacity

PostgreSQL is authoritative for accounts, wallets, jobs and settlement. Redis carries delivery and heartbeats; it is not the credit ledger. Named volumes persist across stop/start. Backups must be written to a disk with enough free space and tested with an isolated restore. No validated backup/restore result is claimed yet.

Local .secrets files are ignored file mounts, not an encrypted production vault. Rotation requires coordinated database-role password and mounted-secret changes; replacing files alone can break access. Keep API and worker credentials separate.

Low disk/RAM can interrupt Docker independently of application correctness. Check both host disks and Docker Desktop resources. Remove only clearly identified disposable artifacts with authorization; never factory-reset Docker or delete project volumes as a shortcut.
