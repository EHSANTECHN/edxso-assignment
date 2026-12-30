# Evidence guide

All cloud reports identify their run URL and tested source in run.json. A passing step inside a failed workflow is not an overall green workflow.

- run-52769924099: passing fresh-build functional/security regression, including core/session/RLS/rate/alert tests.
- run-52772495175: passing real-browser, measured 50-user comparison, dependency/secret scans and filtered app-image gate after remediation.
- run-52772490530: passing continuous real-browser mode and measured frontend incident/recovery with local notifications.
- Earlier directories retain the before-remediation scan findings and prior measurements. They are not overwritten as though they had passed.

Scope limits: isolated GitHub runner results do not prove the existing Codespaces port-forwarding session was updated or repaired. Container scanning currently gates the app image's fixable HIGH/CRITICAL findings; lower/unfixed findings and other service/browser images are not claimed absent. Raw passwords/tokens and initial local screenshots were not uploaded.

Generated report PDFs, page previews, diagrams and load plots are under output/ after their document run is verified.


## Candidate-captured monitoring evidence

These are candidate-provided screenshots, visually reviewed as images. They are separate from the timestamped isolated CI reports and do not establish fresh timing measurements.

| File | What is visible | Scope |
| --- | --- | --- |
| [Dashboard overview](<grafana-dashboard.png. (1).png>) | Request rate, HTTP errors, p95 latency, queue, worker and dispatcher panels | Candidate's running demo |
| [Healthy user journey](<grafana-dashboard.png. (2).png>) | Frontend journey 1, no firing alerts, completed jobs 156 | Candidate's earlier healthy screenshot |
| [Alert firing](grafana-alert-firing.png) | Frontend journey 0, FrontendJourneyFailed firing, one active alert | Candidate's saved earlier drill screenshot; not attributed to the latest recovery session |
| [Recovered dashboard](grafana-recovered.png.png) | Frontend journey 1, firing alerts 0, completed jobs 190 | Candidate's later recovery screenshot |

The screenshots were reviewed for visible credentials before publication; none were visible in these captures. Public code and evidence do not grant runtime access. No extra incident was induced merely to obtain another screenshot. The candidate separately demonstrated Grafana database health from inside its container and from the Codespaces host. Earlier intermittent SQLite lock/startup/forwarding failures were observed; this is evidence of recovery at capture time, not proof of a permanent reliability fix.
