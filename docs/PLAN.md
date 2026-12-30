# Assignment coverage and handoff checklist

The project is a fictional owned demo. Runtime verification was moved to GitHub cloud runners so the candidate's laptop does not perform builds or store downloaded test tools.

| Area from the brief | Implemented evidence | Remaining boundary |
| --- | --- | --- |
| DevOps / background jobs | Fresh-checkout Compose builds, separate worker/dispatcher, migrations, resource limits, Redis/worker fault recovery, measured Locust comparison | Codespaces is a finite-quota development environment, not permanent production hosting |
| Application/API security | Password/session checks, strict inputs, owner-scoped job/artifact access, admin route authorization, headers and redacted logs | Real identity recovery/MFA and production privileged-access review are not provided |
| Database security | Separate API/worker roles, transaction-local RLS, restricted grants, atomic reservations/settlement and audit constraints | Trusted processes and migration administrator remain privileged trust boundaries |
| Bot/scraping protection | Nginx rate/method/body/path controls and measured 60-request before/after enforcement test | Basic gateway, not a managed WAF/CAPTCHA or distributed-account abuse defense |
| Monitoring / incident response | Grafana/Prometheus queries, seven rules, local delivery, optional continuous real Chromium journey; 66.9 s incident detection and 104.73 s recovery | Browser overlay must be enabled for continuous UI coverage; no external paging provider |
| CI/CD security | PR/manual checks, dependency/secret/app-image gates, remediation and retests with saved evidence | No production auto-deploy, enforced branch protection or claim of complete third-party image coverage |
| Visuals / documentation | Architecture/risk Mermaid sources, measured performance report, operations/credit/security runbooks, AI disclosure, four-page postmortem source | Rendered PDF, diagrams and chart were visually reviewed; monitoring screenshots are indexed under evidence/README.md |

## Completed candidate-assisted demonstrations

The candidate manually verified cloud signup/login, successful charging (10 to 9), failed-job release (balance stays 9, reserved 0) and repeat-request idempotency (same ID, no extra charge). Automated cloud tests independently covered these behaviors and additional failure/security cases.

## Final handoff checks

- Read evidence/README.md and actual run.json files; distinguish passed, failed and filtered scan scope.
- Review generated output/ artifacts and the source postmortem.
- The owner applied the cloud helper and supplied monitoring/recovery evidence. Direct assistant operation of that session remains unavailable (HTTP 403).
- Keep ports private and payment details absent for the zero-budget exercise. Stop unused Codespaces; included storage/compute quota is finite.
- The candidate published the repository. Candidate independent review, explanation and formal submission remain owner actions. No real-user refund or external notification was performed.

Scoring reminder from the supplied brief: DevOps 20%, application/API security 20%, database security 15%, bot/scraping protection 15%, monitoring/incident response 10%, CI/CD security 10%, visuals/documentation 10%. This coverage table is not a promised grade or a production certification.
