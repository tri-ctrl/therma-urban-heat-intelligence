"""Bounded lease consumer. Control tables are mutated only through the Java API."""
import hashlib
import json
import logging
import os
import socket
import threading
import time
import uuid
import httpx
from therma_runtime import storage_client
from acquisition import Acquirer, AcquisitionInvalid, canonical
from lst_job import LSTRunner
from cog_job import COGRunner
from vegetation_job import VegetationRunner
from hotspot_job import HotspotRunner
from urban_objects import UrbanObjectRunner

log = logging.getLogger('therma.worker')


class LeaseLost(Exception):
    pass


class InputInvalid(Exception):
    pass


class Consumer:
    def __init__(self, client=None, storage=None):
        self.stop = threading.Event()
        self.thread = None
        self.last_contact = 0.0
        self.client = client or httpx.Client(base_url=os.environ.get('THERMA_CONTROL_URL', 'http://api:8080'), timeout=10, follow_redirects=False,
                                           headers={'X-Therma-Service-Token': os.environ.get('THERMA_INTERNAL_TOKEN', '')})
        self.storage = storage
        self.worker_id = socket.gethostname()[:60] + '-' + uuid.uuid4().hex[:12]

    def post(self, path, body):
        with self.client.stream('POST', path, json=body, timeout=75 if path.endswith('/publish') else 10) as response:
            if response.status_code == 409:
                raise LeaseLost()
            response.raise_for_status()
            data = bytearray()
            for chunk in response.iter_bytes():
                data.extend(chunk)
                if len(data) > 700000:
                    raise InputInvalid('Control metadata exceeded worker limit')
            self.last_contact = time.monotonic()
            return json.loads(data) if data else None

    def check(self):
        if not self.thread or not self.thread.is_alive() or time.monotonic() - self.last_contact > 90:
            raise RuntimeError('Job consumer has no recent control-plane contact')

    def execute(self, claim):
        job = claim['job']
        fence = claim['leaseToken']
        path = '/internal/jobs/' + job['id']
        last_beat = 0.0

        def heartbeat(progress, phase='RUNNING', force=False):
            nonlocal last_beat
            if self.stop.is_set():
                raise LeaseLost()
            if force or time.monotonic() - last_beat >= 30:
                self.post(path + '/heartbeat', {'leaseToken': fence, 'progress': progress, 'phase': phase})
                last_beat = time.monotonic()

        try:
            body = claim['manifestBody'].encode()
            manifest = json.loads(body)
            acquisition = manifest.get('algorithm') == {'id': 'ACQUIRE', 'version': '1.0.0'} and manifest.get('dataMode') == 'REAL'
            tiling = manifest.get('algorithm') == {'id': 'COG_PREPARE', 'version': '1.0.0'} and manifest.get('dataMode') == 'REAL'
            vegetation = manifest.get('algorithm') == {'id': 'VEGETATION', 'version': '1.0.0'} and manifest.get('dataMode') == 'REAL'
            hotspot = manifest.get('algorithm') == {'id': 'HOTSPOT_PERSISTENCE', 'version': '1.0.0'} and manifest.get('dataMode') == 'REAL'
            urban_objects = manifest.get('algorithm') == {'id': 'URBAN_OBJECTS', 'version': '1.0.0'} and manifest.get('dataMode') == 'REAL'
            processing = manifest.get('algorithm') == {'id': 'LANDSAT_LST', 'version': '1.0.0'} and manifest.get('dataMode') == 'REAL'
            if len(body) > 614400 or not (acquisition or processing or tiling or vegetation or hotspot or urban_objects) and (manifest['dataMode'] != 'SYNTHETIC' or manifest['algorithm'] != {'id': 'INPUT_AUDIT', 'version': '1.0.0'} or not 1 <= len(manifest['inputs']) <= 8):
                raise InputInvalid('Unsupported algorithm or manifest')
            client = self.storage or storage_client()
            bucket = os.environ['S3_BUCKET']
            heartbeat(0, force=True)
            if acquisition or processing or tiling or vegetation or hotspot or urban_objects:
                if hashlib.sha256(canonical(manifest['geometry']).encode()).hexdigest() != manifest['geometrySha256']:
                    raise InputInvalid('Approved geometry checksum differs')
                engine = None
                def acquisition_heartbeat():
                    heartbeat(engine.progress if engine else 0)
                engine = (UrbanObjectRunner if urban_objects else HotspotRunner if hotspot else VegetationRunner if vegetation else COGRunner if tiling else LSTRunner if processing else Acquirer)(client, bucket, job['projectId'], acquisition_heartbeat)
                result = engine.run(manifest)
                # Java snapshots outputs under the live fence and returns exact publication bytes.
                body = self.post(path + '/acquisition-result', {'leaseToken': fence, 'result': result})['manifestBody'].encode()
            for index, source in enumerate([] if acquisition or processing or tiling or vegetation or hotspot or urban_objects else manifest['inputs']):
                progress = int(index / len(manifest['inputs']) * 80)
                # Keys derive exclusively from scoped immutable identifiers, never a supplied URI.
                dataset_id = str(uuid.UUID(source['datasetId']))
                project_id = str(uuid.UUID(job['projectId']))
                response = client.get_object(Bucket=bucket, Key=f'projects/{project_id}/datasets/{dataset_id}/original')
                size = 0
                digest = hashlib.sha256()
                with response['Body'] as stream:
                    while chunk := stream.read(65536):
                        heartbeat(progress)
                        size += len(chunk)
                        if size > 33554432 or size > source['byteSize']:
                            raise InputInvalid('Input byte limit exceeded')
                        digest.update(chunk)
                if size != source['byteSize'] or digest.hexdigest() != source['sha256']:
                    raise InputInvalid('Input checksum mismatch')
                heartbeat(int((index + 1) / len(manifest['inputs']) * 80), force=True)
            heartbeat(90, phase='VALIDATING', force=True)
            key = f"projects/{job['projectId']}/runs/{job['runId']}/attempts/{fence}/manifest.json"
            client.put_object(Bucket=bucket, Key=key, Body=body, ContentLength=len(body), ContentType='application/json')
            heartbeat(99, phase='VALIDATING', force=True)
            self.post(path + '/publish', {'leaseToken': fence})
            log.info('Job attempt published job=%s attempt=%s', job['id'], job['attempt'])
        except LeaseLost:
            # Cancellation, shutdown and stale fencing stop at the next bounded window.
            log.info('Job attempt stopped job=%s attempt=%s', job['id'], job['attempt'])
        except Exception as error:
            invalid = isinstance(error, (InputInvalid, AcquisitionInvalid, KeyError, ValueError))
            try:
                self.post(path + '/fail', {'leaseToken': fence, 'errorCode': 'INPUT_INVALID' if invalid else 'STORAGE_UNAVAILABLE', 'transientFailure': not invalid})
            except Exception:
                pass  # An unreachable API leaves the lease to durable expiry/recovery.
            log.warning('Job attempt failed job=%s retryable=%s error_type=%s detail=%s', job['id'], not invalid, type(error).__name__, str(error) if isinstance(error, AcquisitionInvalid) else 'See failure classification')

    def run(self):
        while not self.stop.is_set():
            try:
                claim = self.post('/internal/jobs/claim', {'workerId': self.worker_id})
                if claim is not None:
                    self.execute(claim)
                    continue
            except Exception:
                # Never log exception bodies, connection strings, service tokens or signed URLs.
                log.warning('Control-plane polling unavailable')
            self.stop.wait(2)

    def start(self):
        self.thread = threading.Thread(target=self.run, name='therma-job-consumer', daemon=True)
        self.thread.start()

    def close(self):
        self.stop.set()
        if self.thread:
            self.thread.join(timeout=12)
        self.client.close()
