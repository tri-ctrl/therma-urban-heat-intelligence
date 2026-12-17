-- Additive, immutable per-run OSM catalogue; no changes to source or metric tables.
CREATE TABLE therma.urban_object (
    project_id uuid NOT NULL REFERENCES control.project(id),
    run_id uuid NOT NULL REFERENCES control.analysis_run(id),
    id uuid NOT NULL,
    source_id text NOT NULL CHECK (source_id ~ '^osm:(node|way|relation):[1-9][0-9]*$'),
    source_version integer NOT NULL CHECK (source_version > 0),
    source_updated_at timestamptz,
    timestamp_null_reason text,
    categories jsonb NOT NULL CHECK (jsonb_typeof(categories)='array' AND jsonb_array_length(categories)>0),
    tags jsonb NOT NULL CHECK (jsonb_typeof(tags)='object'),
    source_asset_id uuid NOT NULL REFERENCES therma.acquired_asset(id),
    source_run_id uuid NOT NULL REFERENCES control.analysis_run(id),
    source_sha256 text NOT NULL CHECK (source_sha256 ~ '^[0-9a-f]{64}$'),
    geom geometry(Geometry,4326) NOT NULL CHECK (NOT ST_IsEmpty(geom) AND ST_IsValid(geom)),
    PRIMARY KEY (run_id,id), UNIQUE (run_id,source_id),
    CHECK ((source_updated_at IS NULL) = (timestamp_null_reason IS NOT NULL))
);
CREATE INDEX urban_object_project_run ON therma.urban_object(project_id,run_id,id);
CREATE INDEX urban_object_geom ON therma.urban_object USING gist(geom);
CREATE INDEX urban_object_categories ON therma.urban_object USING gin(categories);
GRANT SELECT,INSERT ON therma.urban_object TO "${applicationRole}";
