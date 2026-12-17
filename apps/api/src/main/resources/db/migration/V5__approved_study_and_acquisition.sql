-- Approval is a separate immutable decision; retain the original PENDING proposal.
CREATE TABLE therma.study_approval (
    id uuid PRIMARY KEY,
    proposal_key varchar(100) NOT NULL,
    proposal_version integer NOT NULL,
    aoi_version_id uuid NOT NULL UNIQUE REFERENCES control.aoi_version(id),
    geometry_sha256 char(64) NOT NULL,
    source jsonb NOT NULL,
    study jsonb NOT NULL,
    decision jsonb NOT NULL,
    approved_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (proposal_key,proposal_version) REFERENCES therma.aoi_proposal(proposal_key,version),
    UNIQUE (proposal_key,proposal_version)
);
REVOKE UPDATE, DELETE ON therma.study_approval FROM "${applicationRole}";

CREATE TABLE therma.acquired_asset (
    id uuid PRIMARY KEY,
    project_id uuid NOT NULL REFERENCES control.project(id),
    run_id uuid NOT NULL REFERENCES control.analysis_run(id),
    provider varchar(30) NOT NULL,
    collection_id varchar(100) NOT NULL,
    item_id varchar(200) NOT NULL,
    asset_name varchar(100) NOT NULL,
    sha256 char(64) NOT NULL,
    byte_size bigint NOT NULL CHECK (byte_size>0),
    metadata jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (project_id,provider,collection_id,item_id,asset_name,sha256)
);
CREATE INDEX acquired_asset_project ON therma.acquired_asset(project_id,created_at);
