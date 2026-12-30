#!/bin/sh
set -eu
export PGPASSWORD="$(cat /run/secrets/db_admin_password)"
psql --host=db --username=postgres --dbname=edxso --set=ON_ERROR_STOP=1 --set=app_password="$(cat /run/secrets/db_app_password)" --set=worker_password="$(cat /run/secrets/db_worker_password)" <<'SQL'
DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='edxso_app') THEN CREATE ROLE edxso_app NOLOGIN; END IF; END $$;
SELECT format('ALTER ROLE edxso_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', :'app_password') \gexec
GRANT CONNECT ON DATABASE edxso TO edxso_app;
GRANT USAGE ON SCHEMA public TO edxso_app;
DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='edxso_worker') THEN CREATE ROLE edxso_worker NOLOGIN; END IF; END $$;
SELECT format('ALTER ROLE edxso_worker WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION BYPASSRLS PASSWORD %L', :'worker_password') \gexec
SQL
for migration in /migrations/*.sql; do
 echo "Applying $(basename "$migration")"
 psql --host=db --username=postgres --dbname=edxso --set=ON_ERROR_STOP=1 --file="$migration"
done
unset PGPASSWORD
