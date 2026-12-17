-- Additive immutable user proposals, separate from observations and scientific results.
CREATE TABLE therma.scenario_version (
    id uuid PRIMARY KEY,
    scenario_id uuid NOT NULL,
    project_id uuid NOT NULL REFERENCES control.project(id),
    aoi_version_id uuid NOT NULL REFERENCES control.aoi_version(id),
    version integer NOT NULL CHECK (version>0),
    predecessor_version_id uuid UNIQUE REFERENCES therma.scenario_version(id),
    definition jsonb NOT NULL CHECK (jsonb_typeof(definition)='object'),
    source_evidence jsonb NOT NULL CHECK (jsonb_typeof(source_evidence)='object'),
    proposal_geom geometry(Geometry,4326) NOT NULL CHECK (ST_IsValid(proposal_geom) AND NOT ST_IsEmpty(proposal_geom)),
    proposal_area_m2 double precision NOT NULL CHECK (proposal_area_m2>0),
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (scenario_id,version)
);
CREATE INDEX scenario_version_project ON therma.scenario_version(project_id,scenario_id,version);
CREATE INDEX scenario_version_geometry ON therma.scenario_version USING gist(proposal_geom);
GRANT SELECT,INSERT ON therma.scenario_version TO "${applicationRole}";
