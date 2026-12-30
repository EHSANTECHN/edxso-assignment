# Zero-budget browser development setup

Status: configuration prepared; no Codespace started and no paid Render resources created. This is a cloud development environment, not permanent public hosting or a verified finished deployment.

## Enforce zero paid usage before starting

Open https://github.com/settings/billing/budgets and verify the Codespaces budget is $0 with usage stopped at the limit. Check Actions separately before running workflows. Do not enable paid overage. If a valid payment method is present, do not assume included quota alone prevents charges. See https://docs.github.com/en/billing/how-tos/set-up-budgets and https://docs.github.com/en/billing/concepts/product-billing/github-codespaces.

GitHub personal Free accounts currently include 120 core-hours and 15 GB-month of Codespaces storage. These are account-wide monthly allowances, not unlimited usage. A two-core machine consumes two core-hours per running hour. Existing usage reduces what remains. Stopped Codespaces still consume storage allowance; delete an unneeded Codespace after preserving wanted source/results. Never delete one that has the only copy of data you need.

## Open in the browser

After verifying the zero-spend limit and available quota, open https://codespaces.new/EHSANTECHN/edxso-assignment and choose the smallest suitable standard machine, starting with two cores. Use the browser editor; do not install or run Docker on the personal laptop for this path.

The dev container enables Docker-in-Docker on GitHub's machine, forwards only the app/monitoring ports, and creates new ignored cloud-only secret files. No local accounts, database contents, passwords or evidence screenshots were uploaded. Existing local demo users will not automatically appear here.

In the browser's Codespaces terminal, run:

~~~bash
docker compose up -d --build --wait --wait-timeout 180
docker compose ps -a
~~~

All building, images and database volumes for these commands live in the Codespace. Keep forwarded ports private; open port 8080 for the app. Register a new fictional account. Do not make the operator API, monitoring or database public. The migration container should exit with code zero; health checks and a successful complete generation must still be verified.

This configuration has been syntax-reviewed only. Container build/start and cloud behavior remain untested until a zero-budget Codespace is authorized to start. Any package/image download happens on GitHub's machine and counts toward its storage allowance. No prebuild, scheduled job or automatic application start is configured.

When finished, stop the Codespace through GitHub. Stopping the browser tab alone is not a reliable shutdown procedure. Avoid leaving development environments running unattended.
