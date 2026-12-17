CREATE TABLE control.project (
  id uuid PRIMARY KEY,
  name varchar(160) NOT NULL CHECK (length(trim(name)) > 0),
  data_mode varchar(9) NOT NULL CHECK (data_mode IN ('REAL', 'SYNTHETIC')),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE control.project_member (
  project_id uuid NOT NULL REFERENCES control.project(id),
  subject varchar(255) NOT NULL,
  role varchar(8) NOT NULL CHECK (role IN ('admin', 'planner', 'analyst', 'reviewer')),
  PRIMARY KEY (project_id, subject)
);
CREATE TABLE control.aoi (
  id uuid PRIMARY KEY,
  project_id uuid NOT NULL REFERENCES control.project(id),
  archived boolean NOT NULL DEFAULT false,
  UNIQUE (id, project_id)
);
CREATE INDEX aoi_project ON control.aoi(project_id, id);
CREATE TABLE control.aoi_version (
  id uuid PRIMARY KEY,
  aoi_id uuid NOT NULL,
  project_id uuid NOT NULL,
  version integer NOT NULL CHECK (version > 0),
  name varchar(160) NOT NULL,
  geom public.geometry(Geometry,4326) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (aoi_id, project_id) REFERENCES control.aoi(id, project_id),
  UNIQUE (aoi_id, version),
  CHECK (public.ST_GeometryType(geom) IN ('ST_Polygon', 'ST_MultiPolygon')),
  CHECK (public.ST_IsValid(geom) AND NOT public.ST_IsEmpty(geom))
);
CREATE INDEX aoi_geom ON control.aoi_version USING gist(geom);
CREATE TABLE control.audit_event (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  project_id uuid NOT NULL REFERENCES control.project(id),
  actor varchar(255) NOT NULL,
  action varchar(40) NOT NULL,
  resource_id uuid NOT NULL,
  occurred_at timestamptz NOT NULL DEFAULT now()
);
