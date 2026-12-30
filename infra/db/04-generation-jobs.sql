BEGIN;

CREATE TABLE IF NOT EXISTS generation_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    idempotency_key UUID NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    credit_cost INTEGER NOT NULL DEFAULT 1,
    attempts INTEGER NOT NULL DEFAULT 0,
    simulate_failure BOOLEAN NOT NULL DEFAULT false,
    result JSONB,
    error_code TEXT,
    lease_token UUID,
    lease_expires_at TIMESTAMPTZ,
    dispatched_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    UNIQUE (user_id, idempotency_key),

    CHECK (
        status IN ('queued', 'running', 'finished', 'failed')
    ),
    CHECK (credit_cost = 1),
    CHECK (attempts >= 0)
);

CREATE INDEX IF NOT EXISTS generation_jobs_user_idx
ON generation_jobs (user_id, created_at);

CREATE TABLE IF NOT EXISTS credit_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES generation_jobs(id),
    kind TEXT NOT NULL,
    amount INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    UNIQUE (job_id, kind),

    CHECK (kind IN ('reserved', 'charged', 'released')),
    CHECK (amount = 1)
);

CREATE UNIQUE INDEX IF NOT EXISTS credit_events_one_settlement
ON credit_events (job_id)
WHERE kind IN ('charged', 'released');

GRANT SELECT, INSERT, UPDATE
ON generation_jobs TO edxso_app;

GRANT SELECT, INSERT
ON credit_events TO edxso_app;

COMMIT;