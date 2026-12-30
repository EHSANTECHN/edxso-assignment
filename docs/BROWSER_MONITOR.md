# Continuous real-browser monitoring

The default small stack retains its authenticated HTTP/configuration probe. The optional compose.browser.yaml overlay replaces that probe's metrics with results from an actual Chromium UI journey. It does not run both generation probes at once.

In the Codespaces cloud terminal:

~~~bash
git pull --ff-only
bash scripts/Start-Cloud.sh browser
~~~

This builds on GitHub's machine. It does not build on the laptop. The helper preserves secret values, selects the matching Compose files in the ignored .env and waits for monitoring readiness. For the smaller HTTP-only mode use bash scripts/Start-Cloud.sh basic.

The browser overlay adds one non-root, read-only service capped at 768 MB with bounded temporary/shared memory and log rotation. Its versioned Playwright image is larger than the default stack, so it consumes additional **cloud** storage and included quota. No browser-control/debugging port is published.

## Journey and alert source

Roughly once per minute, Chromium opens the actual owned UI through Nginx, fills a new fictional registration, verifies the authenticated wallet, submits a real 30-second simulated generation, waits for Finished and verifies balance 9/reserved 0. Each context is closed afterward; tokens/passwords remain in memory and are not logged.

The probe writes only success/config/timing/maintenance/error-type metadata into a private Redis key. The exporter exposes the same Grafana/Prometheus metric names, so existing frontend failure/staleness rules consume the real browser result. Maintenance for the isolated fault/load tests uses the existing bounded pause key.

New fictional accounts avoid a privileged credit-refill API. This deliberately creates small synthetic audit records; it is not a design for indefinite production retention. Stop unused Codespaces and define retention before a real deployment.

The browser is restricted operationally to the trusted demo. It runs Chromium without a sandbox inside the hardened demo container, exposes no remote browser endpoint and must not be repurposed to visit untrusted sites. The separate browser image is not covered by the app-image-only Trivy gate; review/scan its own browser/OS dependencies before production.

## Incident verification

Cloud browser monitor and incident drill is a manually dispatched, isolated CI workflow. It establishes a passing browser baseline with the startup alert resolved, deploys the deliberately wrong localhost API-base override, waits for a new failed browser result and a firing FrontendJourneyFailed alert, and checks local webhook delivery.

The drill restores the base API configuration, reloads the owned proxy, verifies a successful new browser journey and resolved alert/webhook, and records monotonic elapsed seconds. Delivery records must be newer than the corresponding fault/recovery timestamp. The test always attempts restoration and stops its isolated stack. It does not mutate the candidate's existing Codespace.

Read the actual browser-incident-verification.json result and tested commit under evidence/cloud/. The presence of this workflow or document alone is not a measured five-minute detection result.
