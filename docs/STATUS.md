# Current project checkpoint

## Completed and evidenced

- Local API, PostgreSQL, Redis, worker, dispatcher, gateway and monitoring configuration.
- Login, random expiring sessions, owner-scoped jobs and wallet reservations.
- Measured core checks for duplicate submissions, one-time charging, failure release, Redis recovery and controlled worker-crash recovery: evidence/core-verification.json.
- API ownership checks: owner 200, other user 404, anonymous 401, other wallet unchanged: evidence/job-ownership-verification.json.
- Worker metadata recovery after key/registry loss, TTL floor and pipeline behavior: evidence/worker-registration-recovery.json.
- Manual dashboard, frontend-configuration alert/recovery and wallet RLS checks were completed with the candidate.
- Separate API/worker database roles and PostgreSQL row-level security are configured. The API identity is selected server-side from its validated session.

## Current runtime blocker

Docker Desktop stopped during a later restart. Its automated startup failed while saving Docker settings; the backend log reports a cross-drive rename error. Launch attempts through the executable and the Windows shell did not restore the engine.

Open Docker Desktop from the Windows Start menu and wait for its engine. Do not reset Docker or remove its volumes. Existing accounts, credits, jobs and evidence were preserved.

Then resume the project with:

~~~powershell
cd D:\edxso-assignment
docker compose up -d --no-build --wait --wait-timeout 180
~~~

The migration container is expected to exit successfully after schema application.

The ownership test itself already passed. The broader application-security suite is pending rerun after Docker recovery; its earlier connection-refused result was an infrastructure interruption, not evidence that its security assertions passed.

## Next authorized work

1. Rerun scripts/verify_application_security.py after readiness succeeds.
2. Capture measured rate-limit before/after and security-alert evidence.
3. Run and report an actual 50-user Locust comparison.
4. Add and execute dependency, secret and container scanning plus CI release gates.
5. Finish postmortem, operational runbooks, findings register and architecture visuals.
6. Review publication readiness and AI disclosure with the candidate.

This checkpoint is not 90% completion of the full assignment. No public repository or external deployment has been published.
