BEGIN;

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CHECK (username ~ '^[a-z0-9_]{3,32}$'),
    CHECK (role IN ('user', 'admin'))
);

CREATE TABLE IF NOT EXISTS wallets (
    user_id UUID PRIMARY KEY REFERENCES users(id),
    balance INTEGER NOT NULL DEFAULT 10,
    reserved_credits INTEGER NOT NULL DEFAULT 0,

    CHECK (balance >= 0),
    CHECK (reserved_credits >= 0),
    CHECK (reserved_credits <= balance)
);

GRANT SELECT ON users TO edxso_app;

GRANT INSERT (username, password_hash)
ON users TO edxso_app;

GRANT UPDATE (password_hash)
ON users TO edxso_app;

GRANT SELECT ON wallets TO edxso_app;

GRANT INSERT (user_id)
ON wallets TO edxso_app;

GRANT UPDATE (balance, reserved_credits)
ON wallets TO edxso_app;

COMMIT;