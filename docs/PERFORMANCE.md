# Measured 50-user comparison

Evidence: evidence/cloud/run-52769920461/load-comparison.json and its run.json identify the executed source and cloud run.

This is one bounded 45-second observation per configuration, not a sustained benchmark. Fifty authenticated fictional users each submit one 30-second job through Nginx and poll its status. Login/registration happen before measurement. All configured users must be observed concurrently and all submissions must be accepted for the check to pass.

| Measurement | One worker | Three workers |
| --- | ---: | ---: |
| Users observed | 50 | 50 |
| Finished by 45 seconds | 1 | 3 |
| Queued at window end | 48 | 44 |
| Running at window end | 1 | 3 |
| Submission p95 (ms) | 730.0 | 1000.0 |
| Polling p95 (ms) | 270.0 | 590.0 |
| HTTP failures | 0 | 0 |

Scaling from one to three workers increased observed completions within this short window. It did not shorten the simulated 30-second service time. Inspect the measured API latencies separately: more workers is not a claim that every latency improved.

Completed-job latency is based only on the few jobs that finish before the deadline. Remaining queued/running jobs are censored, not treated as quick successes or silently omitted from the state counts. After recording the snapshot, the isolated test stops workers, advances only its own fixture ages and reconciles reservations. Those intentional cancellations are not production failures or natural timeout measurements.

The test source is scripts/verify_load.py and tests/locustfile.py. API memory/CPU limits and worker memory limits come from the committed Compose file. Later report versions also record actual runner CPU/memory/software metadata. No capacity claim is made for the candidate's laptop or a production provider.

Next performance work for a real deployment would include repeated trials, longer steady-state windows, confidence intervals, a sustained arrival process, failure/retry scenarios under load, database connection-pool tuning and a workload based on actual provider behavior.
