# Findings and verification register

Scope: this owned local fictional application, container network and generated test accounts. No third-party targets. Severity describes possible impact if these controls were missing or the demo were exposed; it is not a claim that a production system was compromised.

| ID | Severity / asset | Finding and impact | Owner / correction | Evidence and remaining verification |
| --- | --- | --- | --- | --- |
| F01 | High / wallets and jobs | Cross-user access could expose private results or balances | Backend/security: authenticated owner filters and transaction-local RLS context | Earlier manual RLS PASS screenshot and ownership JSON exist; expanded final security retest pending |
| F02 | High / credit ledger | Duplicate requests, queue delivery or worker retry could charge twice | Backend: wallet locks, per-user idempotency, leases and atomic unique settlement | core-verification.json records executed synthetic fault tests; rerun final-schema regression before release |
| F03 | High / frontend availability | Absolute localhost API base sends browser calls to the user's host | Frontend/release: same-origin relative base and monitored journey | Manual frontend incident firing/recovered screenshots; browser-level timed detection still pending |
| F04 | Medium / content and auth endpoints | Unbounded scraping/login traffic can consume resources | Edge/security: request limits, auth limit, method/body/private-path restrictions | Manual 401/429 observation; controlled measured dry-run/enforcement comparison pending |
| F05 | Medium / worker observability | Lost Redis registry/hash metadata hid an active worker and could cause false alerts | SRE: recovery heartbeat restores metadata and enforces TTL floor | worker-registration-recovery.json: three executed checks PASS; monitor idle operation after final restart |
| F06 | Medium / deployment reproducibility | Mutable base-image and monitoring tags can change across builds | Release: record digests, scan and promote tested immutable images | Application lock file exists; base/service digests and container scans pending |
| F07 | Medium / security verification | No completed CI release gate and final vulnerability scan evidence | Release/security: dependency, secret and image scans with explicit failure policy | Pending; no clean scan claimed |
| F08 | Low / documentation | Earlier README/design described shared credentials and only one published port after design changed | Maintainer: update documents to match API/worker split and loopback operator/monitoring ports | Documentation corrected during current review |

Two-fix before/after plan: compare RLS-disabled visibility inside a single rolled-back administrator transaction against scoped API-role visibility; compare the same 60-request synthetic scrape under temporary dry-run limiting and enforced limiting, restoring configuration in a finally block. No unmeasured result is marked PASS.

The API trusts its server-side session-to-user mapping. A fully compromised trusted application or privileged worker is outside the guarantee of API RLS context. Redis is private to the demo network but has no independent application authentication; network access and trusted containers remain important.

The local operator API port bypasses edge limits. Loopback binding makes that acceptable for this exercise, but production must remove or separately protect that exposure. The gateway is basic traffic control, not a complete WAF, CAPTCHA or distributed bot-defense service.


## Cloud retest updates

- Fresh cloud monitoring, session, ownership, worker-registry and credit/security regression runs succeeded; raw JSON and tested source revisions are under evidence/cloud/.
- Real Chrome verified generation success/failure/replay and the Codespaces Monitoring-link hostname.
- The measured Locust comparison observed 50 users with no HTTP failures. Its short-window limits are retained in PERFORMANCE.md.
- Python dependency audit reported no advisories for the 27 lock entries; Gitleaks reported zero repository-history findings in the saved runs.
- The first app-image scan found five fixable HIGH findings in packaging/networking dependencies bundled with unused runtime installation tooling (msgpack, setuptools and urllib3). The runtime now removes pip/setuptools/ensurepip after installing and checking the application dependencies. The base image is digest-pinned. A subsequent browser/load/scan workflow passed, with zero findings under the configured fixable HIGH/CRITICAL gate. Unfixed or lower-severity findings are outside that filtered gate, not declared absent.
- The current Codespace itself could not be operated remotely: GitHub's Codespaces API returned HTTP 403. Isolated CI verification is not represented as repair of its live browser-forwarding session.
