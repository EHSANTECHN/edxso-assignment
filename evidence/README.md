# Evidence guide

All cloud reports identify their run URL and tested source in run.json. A passing step inside a failed workflow is not an overall green workflow.

- run-52769924099: passing fresh-build functional/security regression, including core/session/RLS/rate/alert tests.
- run-52772495175: passing real-browser, measured 50-user comparison, dependency/secret scans and filtered app-image gate after remediation.
- run-52772490530: passing continuous real-browser mode and measured frontend incident/recovery with local notifications.
- Earlier directories retain the before-remediation scan findings and prior measurements. They are not overwritten as though they had passed.

Scope limits: isolated GitHub runner results do not prove the existing Codespaces port-forwarding session was updated or repaired. Container scanning currently gates the app image's fixable HIGH/CRITICAL findings; lower/unfixed findings and other service/browser images are not claimed absent. Raw passwords/tokens and initial local screenshots were not uploaded.

Generated report PDFs, page previews, diagrams and load plots are under output/ after their document run is verified.
