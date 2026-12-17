"""Record the user's 2026-12-04 exact proposal-v1 approval, without rewriting it.

Requires Flyway V5. Fails closed on source, geometry, provenance or scope mismatch.
No network access, schema DDL, geometry repair or credential handling.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import uuid
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
GEOMETRY_SHA = '49c119b231b7fef64d8eec53084688cb4d7d7d44ca9f8dd8120ce0670d038124'
SOURCE_SHA = '0ad61981422914f9eee246a0b3dd33fe2a2828e5c291799bda872c0853b7e593'
STUDY = {'startDate': '2023-01-01', 'endDate': '2026-12-31', 'seasonMonths': [6, 7, 8, 9],
         'inputCrs': 'EPSG:4326', 'analysisCrs': 'EPSG:32640', 'gridMeters': 100}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def verify_files(directory):
    feature = json.loads((directory / 'proposal.geojson').read_text())
    source = (directory / 'source.osm').read_bytes()
    props = feature['properties']
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA or props['source']['source_sha256'] != SOURCE_SHA:
        raise ValueError('Reviewed OSM source bytes differ')
    if hashlib.sha256(canonical(feature['geometry']).encode()).hexdigest() != GEOMETRY_SHA or props['geometry_sha256'] != GEOMETRY_SHA:
        raise ValueError('Reviewed geometry differs; new approval required')
    root = ET.fromstring(source)
    nodes = {n.get('id'): [float(n.get('lon')), float(n.get('lat'))] for n in root.findall('node')}
    ways = {w.get('id'): w for w in root.findall('way')}
    relation = root.find('relation')
    rings = [[[nodes[n.get('ref')] for n in ways[m.get('ref')].findall('nd')]] for m in relation.findall('member')]
    if relation.get('id') != '4249069' or relation.get('version') != '15' or feature['geometry'] != {'type': 'MultiPolygon', 'coordinates': rings}:
        raise ValueError('Proposal does not exactly reproduce reviewed OSM relation')
    return feature


def sql(statement):
    return subprocess.check_output(['docker', 'compose', 'exec', '-T', 'postgres', 'psql', '-X',
                                   '-U', 'therma_app', '-d', 'therma', '-v', 'ON_ERROR_STOP=1', '-tA'],
                                  input=statement, text=True, cwd=ROOT).strip()


def literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def approve():
    directory = ROOT / 'docs/study-areas/al-reem-proposal-v1'
    feature = verify_files(directory)
    p = feature['properties']
    row = json.loads(sql("SELECT json_build_object('geometry',ST_AsGeoJSON(geom,15)::json,'hash',geometry_sha256,'source',source) FROM therma.aoi_proposal WHERE proposal_key='al-reem-island-osm-4249069' AND version=1;"))
    if row != {'geometry': feature['geometry'], 'hash': GEOMETRY_SHA, 'source': p['source']}:
        raise ValueError('Persisted proposal differs from the reviewed files')
    ids = {name: str(uuid.uuid5(uuid.NAMESPACE_URL, 'therma/al-reem-proposal-v1/' + name))
           for name in ['project', 'aoi', 'version', 'approval']}
    decision = {'actor': 'user', 'basis': 'Explicit scientific approval in conversation on 2026-12-04',
                'scope': 'Exact Al Reem Island proposal v1; June-September 2023-2026; 100 m grid',
                'geometryAltered': False, 'resultValidationStatus': 'PENDING'}
    g = literal(canonical(feature['geometry']))
    result = sql(f"""BEGIN;
      SELECT pg_advisory_xact_lock(4249069);
      INSERT INTO control.project(id,name,data_mode) VALUES ('{ids['project']}','Al Reem Island approved study','REAL') ON CONFLICT DO NOTHING;
      INSERT INTO control.aoi(id,project_id) VALUES ('{ids['aoi']}','{ids['project']}') ON CONFLICT DO NOTHING;
      INSERT INTO control.aoi_version(id,aoi_id,project_id,version,name,geom)
        VALUES ('{ids['version']}','{ids['aoi']}','{ids['project']}',1,'Al Reem Island proposal v1',ST_SetSRID(ST_GeomFromGeoJSON({g}),4326)) ON CONFLICT DO NOTHING;
      INSERT INTO therma.study_approval(id,proposal_key,proposal_version,aoi_version_id,geometry_sha256,source,study,decision)
        VALUES ('{ids['approval']}','al-reem-island-osm-4249069',1,'{ids['version']}','{GEOMETRY_SHA}',{literal(canonical(p['source']))}::jsonb,{literal(canonical(STUDY))}::jsonb,{literal(canonical(decision))}::jsonb) ON CONFLICT DO NOTHING;
      DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM therma.study_approval s JOIN control.aoi_version v ON v.id=s.aoi_version_id
          JOIN control.aoi a ON a.id=v.aoi_id JOIN control.project p ON p.id=v.project_id
          JOIN therma.aoi_proposal proposal ON proposal.proposal_key=s.proposal_key AND proposal.version=s.proposal_version
          WHERE s.id='{ids['approval']}' AND v.project_id='{ids['project']}' AND NOT a.archived AND p.data_mode='REAL'
            AND ST_OrderingEquals(v.geom,ST_SetSRID(ST_GeomFromGeoJSON({g}),4326)) AND ST_OrderingEquals(v.geom,proposal.geom)
            AND s.geometry_sha256='{GEOMETRY_SHA}' AND proposal.geometry_sha256=s.geometry_sha256
            AND s.source={literal(canonical(p['source']))}::jsonb AND proposal.source=s.source
            AND s.study={literal(canonical(STUDY))}::jsonb AND s.decision={literal(canonical(decision))}::jsonb)
        THEN RAISE EXCEPTION 'Approval scope conflict; rollback'; END IF;
      END $$;
      SELECT json_build_object('geometry',ST_AsGeoJSON(v.geom,15)::json,'hash',s.geometry_sha256,'source',s.source,'study',s.study,'decision',s.decision,'dataMode',p.data_mode)
        FROM therma.study_approval s JOIN control.aoi_version v ON v.id=s.aoi_version_id JOIN control.project p ON p.id=v.project_id WHERE s.id='{ids['approval']}';
      COMMIT;""")
    record = json.loads(next(line for line in result.splitlines() if line.startswith('{')))
    if record != {'geometry': feature['geometry'], 'hash': GEOMETRY_SHA, 'source': p['source'], 'study': STUDY, 'decision': decision, 'dataMode': 'REAL'}:
        raise ValueError('Existing active approval conflicts; no geometry overwritten')
    evidence = {'schemaVersion': 1, 'approvalId': ids['approval'], 'projectId': ids['project'],
                'aoiId': ids['aoi'], 'aoiVersionId': ids['version'], 'geometrySha256': GEOMETRY_SHA,
                'source': p['source'], 'study': STUDY, 'decision': decision, 'exactDatabaseCoordinateMatch': True}
    from update_state import atomic_write
    atomic_write(directory / 'approval.json', json.dumps(evidence, indent=2) + '\n')
    print(json.dumps(evidence, indent=2))


if __name__ == '__main__':
    approve()
