CREATE TABLE control.analysis_run (
  id uuid PRIMARY KEY,
  project_id uuid NOT NULL REFERENCES control.project(id),
  aoi_version_id uuid NOT NULL REFERENCES control.aoi_version(id),
  algorithm_id varchar(80) NOT NULL,
  algorithm_version varchar(40) NOT NULL,
  input_manifest jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE control.job (
  id uuid PRIMARY KEY,
  project_id uuid NOT NULL REFERENCES control.project(id),
  run_id uuid NOT NULL UNIQUE REFERENCES control.analysis_run(id),
  idempotency_key varchar(128) NOT NULL,
  request_hash char(64) NOT NULL,
  state varchar(16) NOT NULL CHECK (state IN ('QUEUED','RUNNING','VALIDATING','SUCCEEDED','FAILED','CANCELLED')),
  attempt integer NOT NULL DEFAULT 0 CHECK (attempt BETWEEN 0 AND 3),
  progress integer NOT NULL DEFAULT 0 CHECK (progress BETWEEN 0 AND 100),
  lease_token uuid,
  worker_id varchar(100),
  lease_until timestamptz,
  available_at timestamptz NOT NULL DEFAULT now(),
  error_code varchar(40),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (project_id, idempotency_key),
  CHECK ((state IN ('RUNNING','VALIDATING')) = (lease_token IS NOT NULL AND lease_until IS NOT NULL))
);
CREATE INDEX job_queue ON control.job(available_at, created_at, id) WHERE state='QUEUED';
CREATE INDEX job_expired ON control.job(lease_until) WHERE state IN ('RUNNING','VALIDATING');
CREATE INDEX job_project ON control.job(project_id, id);
-- Durable outbox. Every state/progress transition and its event commit together.
CREATE TABLE control.job_event (
  id bigserial PRIMARY KEY,
  job_id uuid NOT NULL REFERENCES control.job(id),
  payload jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX job_event_replay ON control.job_event(job_id, id);
CREATE TABLE control.run_artifact (
  id uuid PRIMARY KEY,
  run_id uuid NOT NULL UNIQUE REFERENCES control.analysis_run(id),
  lease_token uuid NOT NULL,
  sha256 char(64) NOT NULL,
  byte_size integer NOT NULL,
  manifest jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
