-- Additive historical classification context; original LST cells remain immutable.
CREATE TABLE therma.vegetation_context_cell (
    project_id uuid NOT NULL REFERENCES control.project(id),
    run_id uuid NOT NULL REFERENCES control.analysis_run(id),
    cell_id text NOT NULL,
    valid_fraction double precision NOT NULL CHECK (valid_fraction BETWEEN 0 AND 1.000000001),
    null_reason text,
    class_fractions jsonb,
    PRIMARY KEY (run_id,cell_id),
    CHECK ((class_fractions IS NULL) = (null_reason IS NOT NULL))
);
CREATE INDEX vegetation_context_project_run ON therma.vegetation_context_cell(project_id,run_id);
GRANT SELECT,INSERT ON therma.vegetation_context_cell TO "${applicationRole}";
