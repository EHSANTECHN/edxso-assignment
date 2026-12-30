# Fictional frontend generation incident: blameless postmortem

Status: incident analysis draft based on the supplied assignment facts. Remediation implementation and verification are distinguished below. This document does not claim a production incident occurred in this local demo.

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

Restore a known-good compatible frontend/configuration. Verify the served API base is relative/same-origin, then perform login, generation submission, progress polling and result retrieval from an external user's browser perspective. Verify the wallet before submission, while reserved and after settlement. Observe a successful synthetic journey and the alert returning to normal.

The local demo includes a deliberately incorrect Compose override and manual evidence of a firing frontend-journey alert and recovery. It also has a config-aware authenticated HTTP synthetic. A timed real-browser detection result within five minutes has not yet been established and is not claimed here.

## Credit reconciliation and refund plan

Preserve the original request/job/credit/provider records before mutation. Use a conservative candidate interval from 10:05 through restoration at 14:10, including delayed job completions and retries, then narrow the set using evidence. Correlate stable user, request, job and original debit IDs. Do not rely on a UI counter or count all 312 failures as refundable debits automatically.

Classify each candidate as completed-and-delivered, failed-with-confirmed-debit, already-refunded, uncertain-provider-outcome or missing-audit-data. Reconcile provider outcomes if a real provider exists. Route uncertain cases to manual review instead of charging/refunding speculatively.

Produce a dry-run report with affected account, original debit, confirmed refundable amount, reason and evidence. Obtain finance/incident-owner review. Execute compensations transactionally with a uniqueness key such as (incident_id, original_debit_id), writing an immutable compensation event and wallet adjustment together. Retrying the refund batch must return the existing compensation rather than crediting twice.

The demo's charged/released settlement constraint prevents two terminal settlement actions for one job. A refund after a legitimate recorded charge needs a separate compensation/refund ledger and migration; do not misuse the released reservation event or edit historical charged events. This incident-refund implementation is a proposed follow-up, not an existing capability.

Compare dry-run totals, committed refund totals and unchanged original ledger records. Notify affected users through the approved support process, state the confirmed correction and keep an audit trail. No real users are contacted or refunded by this fictional exercise.

## Corrective actions

| Priority | Owner role | Action | Acceptance and status |
| --- | --- | --- | --- |
| P0, before next release | Frontend owner | Same-origin relative API calls; reject localhost/absolute development bases in release validation | Relative base implemented; full release gate/browser validation pending |
| P0, before next release | Backend owner | Reserve on acceptance; settle once after success; release on failure; durable idempotency and worker leases | Implemented; core fault-test evidence saved; full suite rerun against final schema remains required |
| P0, next business day | Incident/finance owner | Audited idempotent refund workflow for confirmed erroneous debits | Design above; implementation and dry-run pending |
| P1, within two days | SRE owner | Browser journey, alert delivery and measured incident detection within five minutes | Local HTTP/config probe and manual alert/recovery evidence exist; browser/timing gap remains |
| P1, within two days | Release owner | Reviewed immutable image promotion, compatible rollback and CI scan gates | Runbook prepared; CI scans and release rehearsal pending |
| P1, within one week | Security owner | Ownership, RLS, least privilege, scraping controls and retests | Controls implemented; evidence status recorded separately, broader runtime suite pending |
| P2, within one week | SRE owner | Load test, capacity limits and dashboard tuning | Measured 50-user comparison pending |

Owner roles and deadlines are proposed responsibilities for the fictional team. No assignment to a real colleague or external notification has been made.

## Learning and follow-up

Treat the frontend as part of the service boundary: a healthy API does not prove a browser can reach it. Make accounting durable and independently reconcilable. Keep deployment rollback separate from customer-credit repair. Close actions only with recorded tests, measured results and a review of remaining limitations.
