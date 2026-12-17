-- Display cells retain the original 100 m values and explicit missing reasons.
CREATE TABLE therma.tile_cell (
    project_id uuid NOT NULL REFERENCES control.project(id),
    run_id uuid NOT NULL REFERENCES control.analysis_run(id),
    ordinal integer NOT NULL,
    cell_id varchar(60) NOT NULL,
    value double precision,
    null_reason varchar(80),
    valid_fraction double precision NOT NULL CHECK (valid_fraction BETWEEN 0 AND 1.000000001),
    geom geometry(Polygon,32640) NOT NULL,
    PRIMARY KEY (run_id,ordinal),
    UNIQUE (run_id,cell_id),
    CHECK ((value IS NULL) = (null_reason IS NOT NULL))
);
CREATE INDEX tile_cell_project_run ON therma.tile_cell(project_id,run_id);
CREATE INDEX tile_cell_geom ON therma.tile_cell USING gist(geom);
CREATE INDEX tile_cell_mercator ON therma.tile_cell USING gist(ST_Transform(geom,3857));
