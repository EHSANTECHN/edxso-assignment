#!/bin/sh
set -eu
app_password="$(cat /run/secrets/db_app_password)"
psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set=ON_ERROR_STOP=1 --set=app_password="$app_password" <<'SQL'
DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='edxso_app') THEN CREATE ROLE edxso_app NOLOGIN; END IF; END $$;
SELECT format('ALTER ROLE edxso_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', :'app_password') \gexec
GRANT CONNECT ON DATABASE edxso TO edxso_app;
GRANT USAGE ON SCHEMA public TO edxso_app;
SQL
unset app_password
