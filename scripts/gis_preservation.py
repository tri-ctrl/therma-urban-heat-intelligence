"""Read-only original-data and protected-file fingerprints for the GIS phase."""
import argparse,hashlib,json,subprocess,sys,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
query="""
SELECT json_build_object(
 'thermalCells',(SELECT md5(string_agg(row_to_json(t)::text,'' ORDER BY project_id,run_id,ordinal)) FROM therma.tile_cell t),
 'vegetationCells',(SELECT md5(string_agg(row_to_json(t)::text,'' ORDER BY project_id,run_id,cell_id)) FROM therma.vegetation_context_cell t),
 'persistence',(SELECT md5(string_agg(row_to_json(t)::text,'' ORDER BY project_id,run_id,ordinal)) FROM therma.hotspot_cell t),
 'components',(SELECT md5(string_agg(row_to_json(t)::text,'' ORDER BY project_id,run_id,component_id)) FROM therma.hotspot_component t),
 'objects',(SELECT md5(string_agg(row_to_json(t)::text,'' ORDER BY project_id,run_id,id)) FROM therma.urban_object t),
 'sources',(SELECT md5(string_agg(row_to_json(t)::text,'' ORDER BY id)) FROM therma.acquired_asset t),
 'approvals',(SELECT md5(string_agg(row_to_json(t)::text,'' ORDER BY id)) FROM therma.study_approval t),
 'manifests',(SELECT md5(string_agg(row_to_json(t)::text,'' ORDER BY run_id)) FROM control.run_artifact t),
 'migrations',(SELECT json_agg(json_build_object('version',version,'checksum',checksum,'success',success) ORDER BY installed_rank) FROM control.flyway_schema_history),
 'activeJobs',(SELECT count(*) FROM control.job WHERE state IN ('QUEUED','RUNNING','VALIDATING')),
 'dates',(SELECT json_agg(d ORDER BY d) FROM (SELECT DISTINCT manifest->'result'->'summary'->>'sourceAcquiredAt' d FROM control.run_artifact WHERE manifest->'result'->'summary'->>'sourceAcquiredAt' IS NOT NULL) s))
"""
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output');parser.add_argument('--exclude-run',action='append',default=[]);args=parser.parse_args()
excluded=[str(uuid.UUID(value)) for value in args.exclude_run]
if excluded:
 clause=' NOT IN ('+','.join("'"+value+"'::uuid" for value in excluded)+')'
 for table in ['therma.tile_cell','therma.vegetation_context_cell','therma.hotspot_cell','therma.hotspot_component','therma.urban_object','therma.acquired_asset']:
  query=query.replace('FROM '+table+' t)','FROM '+table+' t WHERE t.run_id'+clause+')')
 query=query.replace('FROM control.run_artifact t)','FROM control.run_artifact t WHERE t.run_id'+clause+')')
 query=query.replace('FROM control.run_artifact WHERE manifest', 'FROM control.run_artifact WHERE run_id'+clause+' AND manifest')
r=subprocess.run(['docker','compose','exec','-T','postgres','sh','-c','psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At'],input=query+';',text=True,capture_output=True,check=True,cwd=ROOT)
result={'database':json.loads(r.stdout),'protectedFiles':{},'volumes':sorted(subprocess.check_output(['docker','volume','ls','--format','{{.Name}}'],text=True).splitlines())}
paths=[ROOT/'.env',ROOT/'infrastructure/seaweedfs/s3.json',ROOT/'prototype/index.html',ROOT/'.artifacts/release/therma-LOCAL-RESEARCH-ONLY.tar.gz']+list((ROOT/'apps/api/src/main/resources/db/migration').glob('V*.sql'))+list((ROOT/'docs/study-areas/al-reem-proposal-v1').glob('*'))
for p in paths:
 if p.is_file():result['protectedFiles'][str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
Path(args.output).write_text(json.dumps(result,indent=2)+'\n')
print('Captured read-only data, source, approval, migration, protected-file and volume fingerprints')
