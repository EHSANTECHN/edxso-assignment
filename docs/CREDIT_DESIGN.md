# Database setup and credit guarantees

The core flow uses PostgreSQL as the source of truth, including a durable pending-job record. Redis carries delivery notifications, not the authoritative credit balance.

- A wallet row is locked before accepting a new job. The job, reservation and reserved audit event commit together.
- A unique (user_id, idempotency_key) constraint and wallet lock make duplicate concurrent submissions return the same job. Changed input under the same key is rejected.
- The dispatcher can retry queue delivery after a connection failure. RQ task identifiers include the database job and attempt number.
- A worker can claim only a queued job and receives a new lease token. Settlement requires the current running state and matching token.
- Settlement and reconciliation use the same wallet-then-job lock order. They update balance/reservation, audit ledger and terminal job state in one transaction.
- Only successful completion deducts balance. Simulated failure releases the reservation. Duplicate delivery of a terminal job cannot settle again.
- Expired worker leases are requeued up to three started attempts. After that, or after thirty minutes queued, reconciliation releases the reservation and fails the job.
- The thirty-minute queue deadline is a demo policy, not a promise that all workloads finish in that time.
- A real paid provider also needs provider-side idempotency and provider outcome reconciliation. This demo performs only a thirty-second sleep.

The current database role is a restricted PostgreSQL login, but is shared by API and worker. Application ownership filtering is implemented; database RLS and separate service credentials are not yet implemented. Do not describe this as verified RLS isolation.

## Reproducible schema application

`infra/db/apply-migrations.sh` applies the numbered SQL files with ON_ERROR_STOP. Existing migrations use CREATE IF NOT EXISTS and repeatable GRANT statements. No database deletion or password regeneration is required. A Compose one-shot migration service will run this before application services start.