# Fictional frontend generation incident: blameless postmortem

Status: candidate-review draft based on supplied scenario facts. Remediation evidence is from isolated cloud tests, not a claim that this production incident occurred in the demo.

## Impact and summary

A Friday frontend deployment used http://localhost:8000/api as its API base. In a user's browser, localhost refers to that user's machine. Requests therefore went to the wrong host rather than the intended service.

The supplied scenario reports 312 failed generations and credits deducted, with affected credits not yet refunded at restoration. It does not establish 312 distinct users or the exact number/value of erroneous debits. The historical debit implementation and provider outcomes must be investigated before refund amounts are asserted.

The immediate configuration error explains failed browser requests. The credit deduction requires a separate accounting investigation: the supplied facts alone do not establish precisely where or when that system charged. The proposed design below prevents charging merely because a request was submitted.

## Timeline, IST

| Time | Supplied event |
| --- | --- |
| Friday 10:05 | Manual frontend deployment |
| 10:20 | Generation requests failing and credits being deducted |
| 12:40 | First complaint received through WhatsApp |
| 13:30 | Developer identified the localhost API-base configuration |
| 14:10 | Older frontend version restored manually; refunds still pending |

From the reported failure onset, complaint delay was 2 hours 20 minutes, technical discovery took 3 hours 10 minutes, and mitigation took 3 hours 50 minutes. Deployment to rollback was 4 hours 5 minutes. These are scenario intervals, not measurements from this demo's alert drill.

## Contributing conditions

The release process allowed a development-only absolute URL into browser configuration. Manual promotion lacked a release gate that checked the built/served configuration and an actual user journey. API health alone could remain green when browsers contacted the wrong host. Detection depended on a customer complaint rather than a monitored browser transaction.

The credit behavior exposed inadequate separation between request acceptance, work completion and billing settlement, or insufficient reconciliation of those steps. Exact historical causes remain an investigation item. Recovery restored the frontend but did not automatically reconcile affected debit records. These are system/process gaps, not individual blame.

## Immediate mitigation and verification

Restore a known-good compatible frontend/configuration. Verify the served API base is relative/same-origin, then perform login, generation submission, progress polling and result retrieval from the browser. Verify the wallet before submission, while reserved and after settlement.

The optional continuous Chromium profile now executes the real UI through the owned gateway and feeds browser results into Prometheus. An isolated cloud drill established a healthy baseline, deployed the deliberately wrong localhost API base and observed FrontendJourneyFailed firing in 66.9 seconds from deployment start. After restoring the configuration, a new successful browser journey and resolved alert/webhook were verified in 104.73 seconds. Local firing and resolved deliveries were timestamp-checked. This satisfies the drill's five-minute detection assertion; it is not a promise for every production failure.

Evidence: evidence/cloud/run-52772490530/browser-incident-verification.json and run.json identify the actual tested source. The smaller default mode still uses an HTTP/configuration probe; activate compose.browser.yaml for continuous real-browser coverage.

## Credit reconciliation and refund plan

Preserve the original request/job/credit/provider records before mutation. Use a conservative candidate interval from 10:05 through restoration at 14:10, including delayed job completions and retries, then narrow the set using evidence. Correlate stable user, request, job and original debit IDs. Do not rely on a UI counter or count all 312 failures as refundable debits automatically.

Classify each candidate as completed-and-delivered, failed-with-confirmed-debit, already-refunded, uncertain-provider-outcome or missing-audit-data. Reconcile provider outcomes if a real provider exists. Route uncertain cases to manual review instead of charging/refunding speculatively.

Produce a dry-run report with affected account, original debit, confirmed refundable amount, reason and evidence. Obtain finance/incident-owner review. Execute compensations transactionally with a uniqueness key such as (incident_id, original_debit_id), writing an immutable compensation event and wallet adjustment together. Retrying the refund batch must return the existing compensation rather than crediting twice.

The demo's charged/released settlement constraint prevents two terminal settlement actions for one job. A refund after a legitimate recorded charge needs a separate compensation/refund ledger and migration; do not misuse the released reservation event or edit historical charged events. This incident-refund implementation is a proposed follow-up, not an existing capability.

Compare dry-run totals, committed refund totals and unchanged original ledger records. Notify affected users through the approved support process, state the confirmed correction and keep an audit trail. No real users are contacted or refunded by this fictional exercise.

## Corrective actions

| Priority | Owner role | Action | Acceptance and status |
| --- | --- | --- | --- |
| P0, before release | Frontend owner | Relative API base and built/served browser verification | Implemented; real Chrome journey and routed Codespaces Monitoring-link tests pass |
| P0, before release | Backend owner | Durable reservations, once-only settlement, leases and idempotency | Implemented; nine core checks pass including Redis and killed-worker recovery |
| P0, next business day | Incident/finance owner | Idempotent audited refunds for confirmed historical erroneous debits | Design below/above; real finance execution is outside this fictional demo |
| P1, within two days | SRE owner | Continuous browser journey, alert delivery and detection under five minutes | Optional browser profile tested: 66.9 s to firing; 104.73 s recovery with local delivery |
| P1, before release | Release/security owner | Fresh-checkout CI, dependency/secret/image gates and compatible rollback | Cloud jobs pass; five fixable HIGH runtime-tooling findings remediated; filtered app-image gate is clean |
| P2, within one week | SRE owner | Measured load and capacity/latency review | 50-user short comparison recorded; more workers complete more jobs but API p95 worsens in this run |

Owner roles/deadlines are proposed responsibilities for the fictional team. No real colleague was assigned or contacted. Unfixed/lower-severity image issues, third-party browser/service image coverage, production backup/restore and enforced branch protection remain explicit production follow-ups.

## Learning and follow-up

Treat the frontend as part of the service boundary: a healthy API does not prove a browser can reach it. Make accounting durable and independently reconcilable. Keep deployment rollback separate from customer-credit repair. Close actions only with recorded tests, measured results and a review of remaining limitations.
