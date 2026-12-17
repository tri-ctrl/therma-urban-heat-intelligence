-- Preserve V1-V3 and control.flyway_schema_history in place.
-- All shared application schemas are owned by this single Flyway history.
CREATE SCHEMA IF NOT EXISTS therma;
GRANT USAGE ON SCHEMA public, control, therma TO "${applicationRole}";
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA control TO "${applicationRole}";
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA control TO "${applicationRole}";
REVOKE ALL ON control.flyway_schema_history FROM "${applicationRole}";
ALTER DEFAULT PRIVILEGES IN SCHEMA control, therma
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "${applicationRole}";
ALTER DEFAULT PRIVILEGES IN SCHEMA control, therma
    GRANT USAGE, SELECT ON SEQUENCES TO "${applicationRole}";

-- Operational marker for explicit persistence verification; no scientific data.
CREATE TABLE therma.infrastructure_marker (
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now()
);
COMMENT ON SCHEMA therma IS 'Shared application schema; authoritative migrations in control.flyway_schema_history';

-- Proposals are separate from active control.aoi and have no acquisition authority.
CREATE TABLE therma.aoi_proposal (
    proposal_key varchar(100) NOT NULL,
    version integer NOT NULL CHECK (version > 0),
    name varchar(160) NOT NULL,
    geom public.geometry(MultiPolygon,4326) NOT NULL,
    geometry_sha256 char(64) NOT NULL,
    source jsonb NOT NULL,
    technical_validation jsonb NOT NULL,
    review_status varchar(8) NOT NULL DEFAULT 'PENDING' CHECK (review_status='PENDING'),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (proposal_key, version),
    CHECK (public.ST_IsValid(geom) AND NOT public.ST_IsEmpty(geom))
);
COMMENT ON TABLE therma.aoi_proposal IS 'Unapproved real geographic proposals only. Scientific approval and active AOI creation require a separate explicit decision.';
