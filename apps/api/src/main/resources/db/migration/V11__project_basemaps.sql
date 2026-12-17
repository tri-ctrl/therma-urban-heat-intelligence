-- Additive display configuration only; original observations and approvals are immutable.
CREATE TABLE therma.project_basemap (
    project_id uuid NOT NULL REFERENCES control.project(id),
    id text NOT NULL CHECK (id ~ '^[a-z][a-z0-9-]{0,63}$'),
    configuration jsonb NOT NULL CHECK (jsonb_typeof(configuration)='object'),
    updated_by text NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (project_id,id)
);
GRANT SELECT,INSERT,UPDATE ON therma.project_basemap TO "${applicationRole}";
