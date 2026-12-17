#!/usr/bin/env bash
# Cluster bootstrap only. Flyway owns all application schema DDL and grants.
set -euo pipefail
: "${PGHOST:?}" "${PGUSER:?}" "${PGDATABASE:?}" "${PGPASSWORD:?}"
: "${THERMA_APP_USER:?}" "${THERMA_APP_PASSWORD:?}"
if [[ "$PGDATABASE" != therma || ! "$THERMA_APP_USER" =~ ^[a-z][a-z0-9_]{0,62}$ || "$THERMA_APP_USER" == "$PGUSER" ]]; then
  echo 'Provisioning requires database therma and a distinct, simple application role.' >&2
  exit 1
fi
# Import secrets from environment; quote SQL values and identifiers without logging.
PGDATABASE=postgres psql -X --no-psqlrc -v ON_ERROR_STOP=1 <<'SQL'
SELECT 'CREATE DATABASE therma'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname='therma') \gexec
SQL
psql -X --no-psqlrc -v ON_ERROR_STOP=1 <<'SQL'
\getenv app_user THERMA_APP_USER
\getenv app_password THERMA_APP_PASSWORD
SELECT format('CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS PASSWORD %L', :'app_user', :'app_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname=:'app_user') \gexec
-- Refuse privileged existing roles; never reset passwords or memberships.
SELECT NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)
       AND NOT EXISTS (SELECT FROM pg_auth_members WHERE member=r.oid) AS safe
FROM pg_roles r WHERE rolname=:'app_user' \gset
\if :safe
SELECT format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), :'app_user') \gexec
\else
\echo 'Existing application role has elevated privileges; refusing to change it.'
\quit 1
\endif
CREATE EXTENSION IF NOT EXISTS postgis;
SQL
PGUSER="$THERMA_APP_USER" PGPASSWORD="$THERMA_APP_PASSWORD" psql -X -v ON_ERROR_STOP=1 -tAc 'SELECT current_database(), current_user, public.PostGIS_Version()'
echo 'Database and application role bootstrap verified; Flyway owns schema migrations.'
