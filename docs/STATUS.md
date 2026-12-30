# Project checkpoint

## Implemented and verified in isolated cloud runs

- Authenticated UI/API, PostgreSQL users/wallets/jobs and Redis/RQ delivery.
- API/worker credential separation, scoped RLS and narrow authentication functions.
- Nine core accounting/idempotency/recovery checks; six session/privilege checks; seven application security/alert checks.
- Owner/other-user/anonymous access assertions and worker-registration recovery.
- Real Chrome signup/login, successful/failed generation, safe replay, refresh/login persistence and Codespaces URL regression.
- Thirteen dashboard queries checked through Grafana and Prometheus.
- Fifty concurrent Locust users observed for each one-versus-three-worker trial; zero HTTP failures; measured latency/backlog limits documented.
- Dependency and secret scans pass. Five fixable HIGH runtime-tooling findings were remediated; the configured app-image gate passes.
- Optional continuous real-browser monitoring and timed incident: 66.9 seconds to firing, 104.73 seconds to restored success/resolved notification.
- Cloud-only setup/helper, CI workflows, findings, diagrams, runbooks, AI disclosure and factual postmortem source.

Use evidence/README.md and the actual run.json files for tested source revisions. The four-page PDF, architecture/security diagram previews and measured load chart were generated in successful cloud jobs and visually reviewed.

## Existing interactive Codespace

The candidate's manual cloud success/failure/replay checks passed. The candidate subsequently applied the cloud helper, reported all monitoring verification checks passing, and supplied live Grafana dashboard, alert and recovery screenshots. At the latest recovery capture, frontend journey was 1, firing alerts 0 and completed jobs 190.

Direct assistant terminal access remains unavailable: the Codespaces management API returned HTTP 403. Candidate-executed checks and supplied screenshots are distinguished from assistant-run isolated CI. Intermittent Grafana SQLite lock/startup/forwarding symptoms were observed during manual troubleshooting; a recovered health response/dashboard does not prove that every underlying reliability issue was permanently eliminated.

## Boundaries

This is a public-source fictional assignment demo with private runtime ports, not a production-ready or always-on free hosting service. No paid Render resources, payment method or paid runner was provisioned. Included GitHub quota remains finite. No laptop builds, package installs or report downloads were used during cloud verification.

The candidate made the repository public for assessment. Formal submission, candidate independent review and any production deployment remain owner actions. Real-provider idempotency, a production compensation ledger, external paging, backup/restore rehearsal, enforced branch protection and broader third-party image coverage remain explicit production follow-ups.


## Assessment limitations

The gateway provides measured rate limits and request restrictions, but no interactive bot challenge or managed WAF. This portion of the brief is partial, not fully complete. Branch protection, external paging, all-service image scanning and production refund execution are likewise not claimed implemented. Existing before/after RLS, scraping and app-image reports support the findings register; the visual attack-surface diagram relates assets, threats, controls and evidence.
