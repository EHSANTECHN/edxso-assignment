# Findings and remediation register

Scope: the owned fictional application and isolated cloud fixtures. Severity reflects impact within that design, not a claim of a production compromise. Actual reports, source revisions and run URLs are under evidence/cloud/.

| ID | Severity / asset | Finding and impact | Owner / remediation | Retest and residual scope |
| --- | --- | --- | --- | --- |
| F01 | High / private rows | Missing DB scoping would allow cross-user wallet/job visibility | Backend/security: authenticated server-side transaction context, RLS and least privilege | Seven application-security checks pass, including scoped/missing-context reads and denied cross-user insert/direct debit. Controlled RLS-disabled baseline was rolled back. Compromised trusted API remains outside this guarantee. |
| F02 | High / credits | Duplicated requests/delivery or killed workers could double-charge or strand reservations | Backend: wallet locks, per-user idempotency, matching leases and atomic unique terminal settlement | Nine core checks pass, including Redis interruption, killed worker, no overspend and abandoned reservation release. Fixture timeouts were accelerated explicitly. |
| F03 | High / frontend availability | Browser localhost API base routes requests to the user's machine | Frontend/release/SRE: relative same-origin config and optional continuous Chromium journey | Isolated bad-config drill fired in 66.9 s and recovered in 104.73 s; new browser result plus local firing/resolved deliveries verified. Default small mode remains HTTP/config-only. |
| F04 | Medium / authenticated content | Unbounded scraping and login bursts can exhaust capacity | Edge/security: bearer/IP limits, stricter auth limit, method/body/path restrictions | Controlled 60-request dry-run/enforcement before/after and 401/403/404/405/413 assertions pass. This is not comprehensive distributed bot protection. |
| F05 | Medium / worker discovery | Redis metadata expiry/loss hid an otherwise active worker | SRE: reconstruct discovery metadata and enforce heartbeat TTL floor | Three dedicated Redis DB-15 recovery checks pass; real main queue is not flushed. |
| F06 | High / runtime dependencies | Image scan found five fixable HIGH findings in unused packaging/network tooling (msgpack, setuptools, urllib3) | Release/security: remove pip/setuptools/ensurepip from runtime after install/check; digest-pin application base | Before findings retained in run-52767277287; subsequent image gate has zero fixable HIGH/CRITICAL findings. Unfixed/lower-severity and non-app images are outside this filtered gate. |
| F07 | Medium / release validation | No executed repeatable scan/test gates or evidence | Release/security: bounded PR/manual cloud workflows, pinned checkout and read-only permissions | Functional, browser/load, dependency/secret/app-image checks pass. Branch protection and a production deployment gate are not enforced by this demo. |
| F08 | Medium / database startup | An interrupted initial setup left the API role absent and migrations failed | Maintainer: idempotently ensure both service roles before schema grants | Fresh-checkout cloud builds/migrations and privilege tests pass without resetting volumes. |
| F09 | Medium / non-root availability | Owner-only secret files were unreadable by container service UIDs | Maintainer: keep cloud secret directory owner-only; make assigned read-only file mounts readable by their container UIDs | Fresh cloud API/worker/database/synthetic checks pass; existing secret values are preserved. Local files are not a production vault. |
| F10 | Low / cloud navigation | Monitoring link appended :3000 to an already forwarded Codespaces hostname | Frontend: map forwarded hostname to port 3000; preserve ordinary localhost behavior | Real Chrome checks actual frontend logic for both localhost and routed Codespaces fixture origins. Existing running Codespace must apply the commit; remote session access was denied. |
| F11 | Medium / browser monitoring | crypto.randomUUID is unavailable on the internal non-secure HTTP origin | Frontend: use randomUUID when available, otherwise secure getRandomValues-based UUIDv4 formatting | Browser profile and timed incident pass on internal edge HTTP; real Chrome HTTPS/localhost flow also passes. This key is request idempotency, not an authentication token. |
| F12 | Low / documentation | Earlier documents described obsolete shared roles/one port and overstated unfinished verification | Maintainer: cloud-first docs, explicit trust/scan/test scope and AI disclosure | Coverage/status/evidence now distinguish implementation, actual test results, and remaining owner/production actions. |

## Before/after evidence

RLS: the isolated administrator transaction temporarily disabled wallet RLS, measured wider visibility and rolled back. API-role scoped reads then see only one user's wallet, missing context sees none, and another user's access is denied. No persisted policy weakening was left behind.

Scraping: the same authenticated 60-request/10-client fixture ran first under temporary rate-limit dry-run and then under restored enforcement. The report records actual response counts, including 429s after enforcement. Original proxy configuration was restored in finally.

Image: the five HIGH scanner findings before remediation and the clean filtered gate afterward are retained as separate reports. No scanner was disabled or global ignore rule added to obtain a passing result.

## Remaining operational limits

The API's RLS identity is chosen by trusted server code. Worker/migration privileges, private Redis access and local operator endpoints remain explicit trust boundaries. The optional browser image and other third-party service images are not included in the current app-image scan gate. Production needs broader image coverage, managed secrets, backup/restore testing, external paging, real-provider reconciliation and an audited compensation ledger.

The existing Codespaces browser-forwarding problem was not remotely verified as repaired: the available Codespaces API returned HTTP 403. Fresh isolated CI tests are not presented as control over that session. The guarded cloud handoff is ready for the owner.
