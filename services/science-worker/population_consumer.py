"""Add population dispatch without changing the retained general-purpose consumer."""
import hashlib
import json
import os
import time
from consumer import Consumer, LeaseLost
from acquisition import canonical
from population_source import PopulationRunner
from therma_runtime import storage_client


class PopulationConsumer(Consumer):
    def execute(self, claim):
        snapshot = json.loads(claim['manifestBody'])
        if snapshot.get('algorithm', {}).get('id') != 'POPULATION':
            return super().execute(claim)
        job, fence = claim['job'], claim['leaseToken']
        path = '/internal/jobs/' + job['id']
        last_beat = 0.
        def heartbeat():
            nonlocal last_beat
            if self.stop.is_set():
                raise LeaseLost()
            if time.monotonic() - last_beat >= 30:
                self.post(path + '/heartbeat', {'leaseToken': fence, 'progress': 10, 'phase': 'RUNNING'})
                last_beat = time.monotonic()
        try:
            if snapshot.get('algorithm') != {'id': 'POPULATION', 'version': '1.1.0'} or snapshot.get('dataMode') != 'REAL' or hashlib.sha256(canonical(snapshot['geometry']).encode()).hexdigest() != snapshot['geometrySha256']:
                raise ValueError('Exact approved population manifest required')
            storage = self.storage or storage_client()
            heartbeat()
            result = PopulationRunner(storage, os.environ['S3_BUCKET'], job['projectId'], heartbeat).run(snapshot)
            body = self.post(path + '/acquisition-result', {'leaseToken': fence, 'result': result})['manifestBody'].encode()
            self.post(path + '/heartbeat', {'leaseToken': fence, 'progress': 90, 'phase': 'VALIDATING'})
            storage.put_object(Bucket=os.environ['S3_BUCKET'], Key=f"projects/{job['projectId']}/runs/{job['runId']}/attempts/{fence}/manifest.json", Body=body, ContentLength=len(body), ContentType='application/json')
            self.post(path + '/publish', {'leaseToken': fence})
        except LeaseLost:
            return
        except Exception as error:
            try:
                self.post(path + '/fail', {'leaseToken': fence, 'errorCode': 'INPUT_INVALID' if isinstance(error, (ValueError, KeyError)) else 'WORKER_ERROR', 'transientFailure': not isinstance(error, (ValueError, KeyError))})
            except Exception:
                pass
