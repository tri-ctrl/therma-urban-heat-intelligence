-- Additive A02 publication, separate from immutable thermal and vegetation datasets.
CREATE TABLE therma.hotspot_cell (
    project_id uuid NOT NULL REFERENCES control.project(id),
    run_id uuid NOT NULL REFERENCES control.analysis_run(id),
    ordinal integer NOT NULL,
    cell_id text NOT NULL,
    valid_observations integer NOT NULL CHECK (valid_observations BETWEEN 0 AND 20),
    valid_dates integer NOT NULL CHECK (valid_dates BETWEEN 0 AND valid_observations),
    median_anomaly_k double precision,
    anomaly_iqr_k double precision CHECK (anomaly_iqr_k >= 0),
    persistence double precision CHECK (persistence BETWEEN 0 AND 1),
    null_reason text,
    interval95 jsonb,
    area_m2 double precision NOT NULL CHECK (area_m2 > 0 AND area_m2 <= 10000.0001),
    geom geometry(Polygon,32640) NOT NULL,
    PRIMARY KEY (run_id,ordinal), UNIQUE (run_id,cell_id),
    CHECK ((persistence IS NULL) = (null_reason IS NOT NULL)),
    CHECK (persistence IS NULL OR (valid_observations >= 5 AND valid_dates >= 5)),
    CHECK ((median_anomaly_k IS NULL) = (valid_observations = 0))
);
CREATE INDEX hotspot_cell_project_run ON therma.hotspot_cell(project_id,run_id);
CREATE INDEX hotspot_cell_geom ON therma.hotspot_cell USING gist(geom);
CREATE TABLE therma.hotspot_component (
    project_id uuid NOT NULL REFERENCES control.project(id),
    run_id uuid NOT NULL REFERENCES control.analysis_run(id),
    component_id text NOT NULL,
    cell_ids jsonb NOT NULL CHECK (jsonb_array_length(cell_ids) >= 3),
    area_m2 double precision NOT NULL CHECK (area_m2 > 0),
    geom geometry(MultiPolygon,32640) NOT NULL CHECK (ST_IsValid(geom)),
    PRIMARY KEY (run_id,component_id)
);
CREATE INDEX hotspot_component_project_run ON therma.hotspot_component(project_id,run_id);
CREATE INDEX hotspot_component_geom ON therma.hotspot_component USING gist(geom);
GRANT SELECT,INSERT ON therma.hotspot_cell,therma.hotspot_component TO "${applicationRole}";
