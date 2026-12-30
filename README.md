# EDXSO fictional studio demo

Current milestone: authenticated, credit-aware background generation with durable dispatch, RLS, gateway controls and local monitoring. See docs/STATUS.md for the current runtime blocker and remaining work. This is a local internship-assignment demo, not the complete final submission.

## Open the running app

- API explorer: http://localhost:8000/docs
- Dependency readiness: http://localhost:8000/health/ready

## Start or resume

Keep Docker Desktop running. From PowerShell:

```powershell
cd D:\edxso-assignment
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Start.ps1
```

The helper creates missing local secret files without displaying them, preserves existing secrets, builds the application and starts Compose. The one-shot `migrate` service applies the numbered SQL files before API, worker and dispatcher start. It exits successfully after applying the schema; that stopped migration container is expected.

Do not regenerate database passwords or remove database volumes to fix ordinary startup errors.

## Services

| Service | Purpose |
| --- | --- |
| api | Registration, login, current wallet, generation requests and owner-scoped job status |
| worker | Runs simulated 30-second generation in a separate container |
| dispatcher | Publishes durable PostgreSQL job records to Redis and reconciles abandoned work |
| db | PostgreSQL users, sessions, wallets, jobs and immutable-to-app settlement events |
| redis | RQ delivery queue and dispatcher heartbeat |
| migrate | One-shot, repeatable schema application before application startup |

Only localhost:8000 is published. PostgreSQL and Redis are private to the Docker backend network. Local Compose secrets are file mounts, not an encrypted production secrets manager.

## One generation journey

1. Register a fictional username with a new demo-only password. New wallets start with 10 fictional credits.
2. Log in and keep the returned session token private.
3. In Swagger, use Authorize and paste only the token. The browser adds the Bearer header.
4. POST /api/generate with a fresh UUID in Idempotency-Key and body {"simulate_failure": false}.
5. HTTP 202 returns a database job ID immediately. One credit is reserved, not charged.
6. GET /api/jobs/{job_id} reports queued, running, finished or failed for the logged-in owner only.
7. Success reduces balance by one and clears the reservation. Failure clears the reservation without reducing balance.
8. Repeating the same key and input returns the same job. Use a new key only for a genuinely new generation.

Do not publish login responses, Authorization headers, passwords, .env or .secrets. Swagger's Curl section includes the session token when authorized.

## Verified behavior

See evidence/core-verification.json and evidence/session-verification.json for actual executed checks. The test scripts are scripts/verify_core.py and scripts/verify_sessions.py. They use synthetic accounts and never print credentials.

The core test temporarily restarts Redis and kills/restarts the worker. It accelerates the lease or queue age of specifically created synthetic jobs to exercise recovery. Those interventions are recorded in the evidence and are not presented as natural elapsed-time measurements. Run fault tests only on this owned local demo.

## Commands

```powershell
docker compose ps
docker compose logs --tail 30 api worker dispatcher
docker compose stop
docker compose up -d --wait
```

Stopping containers preserves database and Redis volumes. A healthy dispatcher means its recent Redis heartbeat exists; worker job outcomes are verified separately.

## Implementation and limits

- Passwords use Argon2id via pwdlib. Random session tokens have SHA-256 digests stored in PostgreSQL and expire after eight hours.
- SQL values are parameterized. Jobs are filtered by the authenticated owner.
- The PostgreSQL application role is not a superuser and cannot create databases, roles or public tables. It cannot update/delete credit audit events.
- A wallet lock, per-user idempotency key, worker lease token and one-settlement constraint prevent the duplicate-charge cases tested so far.
- Recovery retries expired worker attempts up to three started attempts. Jobs queued beyond thirty minutes are failed and reservations released.
- This simulates generation; a real paid provider additionally needs provider-side idempotency and outcome reconciliation.
- API and worker have separate database credentials. API row policies limit wallets, jobs and credit events to the authenticated server-side user context. The trusted worker has table-limited BYPASSRLS privileges for reconciliation. Narrow authentication functions use a non-login definer role. These boundaries do not protect against a fully compromised trusted application server.
- Nginx provides local rate limits, method/body restrictions and private-path filtering. This is a basic gateway, not a managed WAF or human/bot challenge system. Prometheus/Grafana and seven alert rules with a local notification receiver are configured. Full CI scanning, measured 50-user load evidence and final reports are still pending.
- No public deployment or GitHub publication has been performed.

## Dependency versions

backend/requirements.txt lists direct dependencies. backend/requirements.lock captures the installed transitive versions used for the verified milestone; Docker builds install the lock file. When intentionally changing dependencies, update both and rerun relevant checks. Base-image digests and automated vulnerability scans remain future work.

See docs/CREDIT_DESIGN.md, docs/PLAN.md and AI_USAGE.md for the design, remaining assignment work and AI disclosure.