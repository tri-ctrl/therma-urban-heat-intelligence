"""Opt-in bounded local acceptance: three API-cold rounds, three fresh browser sessions each."""
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if os.environ.get('THERMA_GIS_COLD')!='1':raise SystemExit('Set THERMA_GIS_COLD=1 to run the authorized retained-study acceptance')
output=Path(os.environ.get('THERMA_GIS_COLD_OUTPUT',str(ROOT/'.artifacts/TH-030')));output.mkdir(exist_ok=True,parents=True)
for n in range(1,4):
    check=subprocess.run(['docker','compose','exec','-T','postgres','sh','-c','psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At'],input="SELECT count(*) FROM control.job WHERE state IN ('QUEUED','RUNNING','VALIDATING');",text=True,capture_output=True,check=True,cwd=ROOT)
    if check.stdout.strip()!='0':raise SystemExit('Active jobs: do not restart the API during processing')
    with (output/f'cold-round-{n}.log').open('w') as log:
        subprocess.run(['docker','compose','restart','api'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=90)
        subprocess.run(['docker','compose','up','-d','--no-deps','--wait','api'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=90)
        env={**os.environ,'BASE_URL':os.environ.get('BASE_URL','http://127.0.0.1:3001'),'THERMA_GIS_TIMING_OUTPUT':str(output/f'cold-round-{n}.json')}
        subprocess.run(['npm','--prefix','apps/web','run','test:e2e','--','gis-cold.spec.ts','--project=desktop','--workers=1','--output='+str(output/f'playwright-cold-round-{n}')],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
    print(f'PASS cold round {n}: three fresh authenticated sessions',flush=True)
rounds=[json.loads((output/f'cold-round-{n}.json').read_text()) for n in range(1,4)]
summary={'scope':'LOCAL_RESEARCH_ONLY; three API restarts; nine fresh authenticated sessions; no production capacity claim','rounds':rounds}
(output/'cold-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print('PASS nine cold-session hydration checks; Hikari pool/timeouts unchanged',flush=True)
