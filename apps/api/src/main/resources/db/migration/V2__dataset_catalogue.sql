CREATE TABLE control.dataset (
  id uuid PRIMARY KEY,
  project_id uuid NOT NULL REFERENCES control.project(id),
  filename varchar(160) NOT NULL,
  expected_sha256 char(64) NOT NULL,
  expected_bytes bigint NOT NULL CHECK (expected_bytes > 0 AND expected_bytes <= 33554432),
  profile jsonb NOT NULL,
  state varchar(16) NOT NULL CHECK (state IN ('AWAITING_UPLOAD','STORED','READY','REJECTED')),
  inspection jsonb,
  failure_reason varchar(500),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX dataset_project ON control.dataset(project_id, id);
