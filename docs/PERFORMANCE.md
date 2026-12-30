# Measured 50-user comparison

Evidence: evidence/cloud/run-52772495175/load-comparison.json and run.json identify the source revision and actual run. This is the default small-stack monitoring mode; the larger optional browser-probe profile was tested separately.

Environment recorded by the actual load process:

~~~json
{
  "platform": "Linux-7.0.0-1024-azure-x86_64-with-glibc2.43",
  "python": "3.14.4",
  "logical_cpus": 2,
  "physical_memory_bytes": 8316989440,
  "runner_os": "Linux",
  "runner_arch": "X64",
  "runner_image": "ubuntu26",
  "runner_image_version": "20261214.36.1",
  "docker_version": "29.4.2"
}
~~~

One 45-second observation per configuration, 50 concurrent authenticated fictional users, one 30-second job per user, requests through Nginx. Registration/login happen before measurement; polling is once per second. API limits are 0.75 CPU/256 MB and each worker is capped at 256 MB as defined in Compose.

| Measurement | One worker | Three workers |
| --- | ---: | ---: |
| Users observed | 50 | 50 |
| Finished by 45 seconds | 1 | 3 |
| Queued at deadline | 48 | 44 |
| Running at deadline | 1 | 3 |
| Submission p95 (ms) | 1400.0 | 1700.0 |
| Polling p95 (ms) | 1200.0 | 2500.0 |
| HTTP failures | 0 | 0 |

Three workers completed more jobs within the same observation window. API p95 did not improve and was worse for this run. Shared-runner contention is a possible explanation, not a measured causal conclusion. Scaling does not shorten the simulated service time.

Finished-only completion latency has one/three samples; it cannot characterize all 50 users or establish a production tail-latency SLO. Unfinished jobs are censored at the deadline and all queued/running state counts are retained. After measurement, only test fixture ages are accelerated and their reservations reconciled; those deliberate cancellations are not application errors or natural timeout measurements.

Source: scripts/verify_load.py and tests/locustfile.py. The result is a bounded comparative demonstration, not sustained capacity, a statistical confidence interval, or a benchmark for the candidate's laptop.
