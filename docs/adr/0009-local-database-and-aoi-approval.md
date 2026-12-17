# ADR 0009: Preserve the local database and stage geographic proposals

Date: 2026-12-04. Status: accepted for local engineering; scientific AOI approval pending.

The user explicitly authorized local database provisioning, users, permissions,
extensions, Flyway migrations and integration tests. Existing PostgreSQL 16.16 /
PostGIS 3.7.0 is healthy in volume `therma_postgres-data`, database `therma`, host
port 55433. Preferred port 55432 belongs to unrelated `dragonfly-postgis`.
Reuse this database and volume. Keep the existing administrator `therma` and its
password, privately recorded in ignored `.env`; create separate `therma_app`
credentials for runtime connections. Never reset an existing role password.

Flyway remains the only application migration owner. Preserve V1-V3 bytes,
checksums, tables and `control.flyway_schema_history`. Configure Flyway with
`default-schema=control`, `schemas=control,therma`, validation enabled and clean
disabled. V4 adds shared schema `therma`, operational persistence markers and
unapproved AOI proposals, and grants bounded CRUD/sequence privileges. Existing
control tables remain in place for compatibility. No data or history is moved or
duplicated. New shared application objects belong in `therma`; Python has no
Alembic history and executes no application DDL. Cluster bootstrap alone creates
the database, restricted login and PostGIS extension idempotently. Flyway uses
the retained administrator, while Spring JDBC and Python use `therma_app`.
Runtime roles cannot create schema objects or read/write Flyway history.

Database passwords are required environment values without tracked defaults.
Existing local values live only in `.env` (0600), which Git ignores. CI generates
random ephemeral passwords per job. No database credentials are committed.

The user authorized preparing a REAL geographic proposal for Al Reem Island,
not scientific approval or synthetic promotion. Archive OpenStreetMap relation
4249069 and its versioned member/node response, preserve WGS84 longitude/latitude
coordinates, compute validity and geodesic/UTM area in PostGIS, and retain ODbL
attribution. This is a crowdsourced coastline group, not an official cadastral or
administrative boundary. Present all three mapped components and their areas.
No geometry repair or simplification is applied. Save the proposal in files and
`therma.aoi_proposal`, entirely separate from active `control.aoi`. Database
proposal rows accept only PENDING review status. Technical topology checks never
imply scientific validation. Acquisition and active REAL AOI creation remain
blocked until the user explicitly approves the exact geometry and study window.
