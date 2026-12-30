# Cloud handoff

Source lives in the private EHSANTECHN/edxso-assignment GitHub repository. No paid Render resources have been created. GitHub's standard cloud runners perform isolated verification; the candidate uses a browser Codespace for the interactive demo. No build/dependency/report artifact downloads are required on the laptop.

## Start or apply source changes in the existing Codespace

In its cloud terminal, the owner can run:

~~~bash
git pull --ff-only
bash scripts/Start-Cloud.sh browser
~~~

The browser overlay is the full continuous-UI monitoring mode. basic selects the smaller HTTP/configuration mode. The script does not run on a normal laptop environment. Builds and volumes remain on the cloud host; it preserves existing secret values and does not delete volumes.

Use private forwarded port 8080 for the app, 3000 for Grafana and 9090 for Prometheus. The operator API port 8000 bypasses Nginx controls. A Codespaces forwarding 404/502 is not enough to diagnose application health; compare container/HTTP/query evidence before restarting anything.

## Current access boundary

GitHub API access can maintain repository files and run cloud workflows, but the Codespaces management request returned HTTP 403. Repository changes therefore do not automatically update the existing running Codespace, and isolated CI results do not prove its current browser-forwarding session has been repaired. No unsupported remote-control method was used.

## Quota and data

The account screenshot showed no valid payment method; GitHub blocks extra Codespaces/Actions usage when the included allowance is consumed. Do not add a payment method or raise a spending limit for this zero-budget exercise. The included quota is finite. Stop Codespaces when not using them; stopped environments still use storage allowance.

The source upload excluded local secrets, environment files, database volumes and evidence screenshots. Cloud databases start with new fictional accounts. Nothing here migrates personal files or real customer data. Preserve source and wanted test results before deleting an unused development environment.

The report and verification workflows do not provision an always-on public service. They are cloud execution and evidence, not permanent production hosting.
