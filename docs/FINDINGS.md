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
