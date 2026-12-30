# Security boundaries and residual risks

The scope is the owned fictional local/cloud demo. No third-party service is attacked. Nothing in this report asserts production compliance.

## Identity and authorization

Passwords use Argon2id via pwdlib. Login verifies a dummy hash for unknown usernames. Random bearer sessions are returned once, kept in browser memory, stored only as SHA-256 digests in PostgreSQL and expire after eight hours. The session endpoint rejects expired/revoked/fabricated tokens. This demo does not have MFA, account recovery or an externally managed identity provider.

Client-provided role injection is rejected by strict request models. Only an authenticated administrative identity may use the administrative demonstration route. Production administration needs a separately reviewed operational process; registration never grants admin.

GET job status and fictional downloadable artifacts require the owning authenticated user. Other users receive 404; anonymous callers receive 401. SQL values are parameterized. UUID validation and fixed SQL statements constrain input.

## Database trust model

The API uses edxso_app with no superuser, role/database creation or BYPASSRLS rights. It cannot directly read users/sessions or debit wallet balances. Narrow authentication functions are owned by a separate non-login role and have fixed search paths and restricted EXECUTE grants.

The API selects app.user_id from the validated server-side session for each transaction. RLS then scopes wallets, jobs and credit events. Missing context denies row access. A malicious HTTP caller cannot choose this context directly.

This is not protection against a fully compromised trusted API that can issue arbitrary database calls: that process controls its transaction context and can invoke its granted authentication functions. The separate edxso_worker login has table-limited BYPASSRLS access needed for cross-user dispatch/reconciliation; it is trusted, not an ordinary end-user identity. Migration uses a separate administrator secret.

Wallet locks, unique per-user idempotency keys, lease-token matching and a unique terminal-settlement constraint protect the tested double-charge cases. Events are immutable to the API; privileged administrators can still alter database data. Backups, privileged-access monitoring and a separate audited compensation ledger remain operational responsibilities.

## Gateway and browser

Nginx applies per-bearer/IP request limits, a stricter authentication limit, a request-body cap, allowed methods and private/source-path filtering. Tokens are not included in structured access logs. Direct local operator port 8000 bypasses these controls and must not be published to untrusted clients.

These are basic traffic controls, not a managed WAF, CAPTCHA, distributed-account abuse defense or complete scraping prevention. A valid account making low-rate requests can still retrieve its permitted fictional content. A malicious client can invent bearer strings, so token-keyed limiting also relies on the per-IP backstop and application validation.

The API sets response security headers. Same-origin relative API configuration avoids a browser localhost target. Backend secrets are not placed in the served JavaScript. The public API-base setting is routing configuration, not a secret.

## Container and network boundaries

Application containers run as a non-root UID with read-only root filesystems, bounded temporary storage, dropped capabilities and no-new-privileges. PostgreSQL and Redis remain on the private backend network; selected HTTP operator ports bind to loopback and Codespaces forwarded ports remain private.

Each service sees only its assigned file secret mounts. In the cloud host, the secret directory is owner-only while files use read permissions needed by their explicitly mounted container UIDs. Compose file mounts are not an encrypted vault.

Redis has no independent authentication in this private-network demo. A compromised trusted container with Redis access remains a risk. PostgreSQL/Redis volumes persist within their host lifecycle; Codespaces should not be treated as production backup storage.

## Monitoring and release evidence

In the default basic mode, the exporter checks served API configuration and an authenticated HTTP generation journey. The optional compose.browser.yaml mode replaces these probe results with a continuous real Chromium UI journey. The cloud helper selects this browser mode by default; basic remains explicitly HTTP/configuration-only. A separate isolated real-Chrome suite also exercises the UI. See BROWSER_MONITOR.md for resource and retention limits.

Seven alert rules cover frontend/probe health, worker loss, backlog/failure and authorization/request-volume anomalies. Alertmanager delivers only to an internal webhook audit receiver; there is no external paging integration.

Security and load claims must point to executed evidence. Scan failures are not waived by labels such as demo or low impact. See CI_SECURITY.md for the current release-blocking policy and its filtering limits.
