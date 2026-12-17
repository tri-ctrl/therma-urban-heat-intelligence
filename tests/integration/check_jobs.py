"""Actual Java/OIDC/Postgres/S3 job acceptance. Every input is SYNTHETIC.

Run manual tests with the consumer stopped, then consumer tests with it running.
Only this suite's own job clocks are advanced; production lease settings are unchanged.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import sys
import time
import unittest
import uuid
import httpx
import jsonschema
from check_workspace import API, CONTRACT, call, token, WorkspaceAcceptance
from check_catalogue import metadata, put_content
from check_stack import connection
from therma_runtime import storage_client


def internal(path, body, authorized=True):
    headers = {'X-Therma-Service-Token': os.environ['THERMA_INTERNAL_TOKEN']} if authorized else {}
    response = httpx.post('http://api:8080/internal/jobs' + path, json=body, headers=headers, timeout=15)
    return response.status_code, response.json() if response.content else None


class JobFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.planner, _ = token('planner')
        cls.outsider, _ = token('outsider')
        cls.reviewer, cls.reviewer_id = token('reviewer')

    def expect(self, status, method, path, body=None, actor=None, headers=None):
        if headers is None:
            actual, result = call(method, path, actor or self.planner, body)
        else:
            response = httpx.request(method, API + path, json=body, headers={'Authorization': 'Bearer ' + (actor or self.planner), **headers}, timeout=15)
            actual, result = response.status_code, response.json()
        self.assertEqual(actual, status, f'{method} {path}: {actual} {result}')
        if result is not None:
            schema = 'Problem' if status >= 400 else 'RunManifest' if '/manifest' in path else 'JobPage' if 'items' in result else 'Job' if 'runId' in result else None
            if schema:
                jsonschema.validate(result, {'$ref': '#/components/schemas/' + schema, 'components': CONTRACT['components']}, format_checker=jsonschema.FormatChecker())
        return result

    def setUp(self):
        self.jobs = []
        self.project = self.expect(201, 'POST', '/projects', {'name': 'SYNTHETIC job acceptance ' + uuid.uuid4().hex, 'dataMode': 'SYNTHETIC'})['id']
        self.aoi = self.expect(201, 'POST', f'/projects/{self.project}/aois', {'name': 'Synthetic boundary', 'geometry': WorkspaceAcceptance.geometry()})['id']
        self.original = b'lon,lat,time,value\n54.4,24.4,2026-07-01T08:00:00Z,0\n'
        profile = metadata({'longitudeColumn': 'lon', 'latitudeColumn': 'lat', 'timestampColumn': 'time', 'valueColumn': 'value'})
        self.dataset = self.expect(201, 'POST', '/datasets/upload', {'projectId': self.project, 'filename': 'synthetic-job.csv', 'sha256': hashlib.sha256(self.original).hexdigest(), 'byteSize': len(self.original), 'profile': profile})['id']
        self.assertEqual(put_content(self.dataset, self.planner, self.original)[0], 200)
        self.assertEqual(self.expect(200, 'POST', f'/datasets/{self.dataset}/finalize')['state'], 'READY')
        self.request = {'projectId': self.project, 'aoiVersionId': self.aoi, 'algorithmId': 'INPUT_AUDIT', 'algorithmVersion': '1.0.0', 'datasetIds': [self.dataset], 'config': {}}
        self.addCleanup(self.cleanup_jobs)

    def cleanup_jobs(self):
        for job in self.jobs:
            self.expect(200, 'POST', f'/jobs/{job["id"]}/cancel')

    def submit(self, key=None, request=None, status=202):
        result = self.expect(status, 'POST', '/analysis/runs', request or self.request, headers={'Idempotency-Key': key or uuid.uuid4().hex})
        if status == 202:
            self.jobs.append(result)
        return result

    def claim(self):
        status, claim = internal('/claim', {'workerId': 'integration-' + uuid.uuid4().hex})
        self.assertEqual(status, 200, claim)
        return claim

    def update(self, claim, action, status=200, **fields):
        actual, result = internal('/' + claim['job']['id'] + '/' + action, {'leaseToken': claim['leaseToken'], **fields})
        self.assertEqual(actual, status, result)
        return result

    def expedite(self, id, expire=False):
        with connection() as db:
            # IDs are owned by this test. This simulates elapsed time, not scientific evidence.
            db.execute('UPDATE control.job SET ' + ("lease_until=now()-interval '1 second'" if expire else 'available_at=now()') + ' WHERE id=%s AND project_id=%s', (id, self.project))

    def stage(self, claim, body=None):
        job = claim['job']
        storage_client().put_object(Bucket=os.environ['S3_BUCKET'], Key=f"projects/{job['projectId']}/runs/{job['runId']}/attempts/{claim['leaseToken']}/manifest.json", Body=(claim['manifestBody'] if body is None else body).encode())

    def wait_terminal(self, job):
        deadline = time.monotonic() + 75
        while time.monotonic() < deadline:
            result = self.expect(200, 'GET', '/jobs/' + job['id'])
            if result['state'] in ['SUCCEEDED', 'FAILED', 'CANCELLED']:
                return result
            time.sleep(1)
        self.fail('Consumer did not reach terminal state within 75 seconds')


class ManualAcceptance(JobFixture):
    def test_01_idempotency_roles_and_request_guards(self):
        key = uuid.uuid4().hex
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = list(pool.map(lambda _: self.submit(key), range(2)))
        self.assertEqual(jobs[0]['id'], jobs[1]['id'])
        self.submit(key, {**self.request, 'aoiVersionId': str(uuid.uuid4())}, status=409)
        self.expect(404, 'GET', '/jobs/' + jobs[0]['id'], actor=self.outsider)
        self.expect(404, 'GET', '/jobs?projectId=' + self.project, actor=self.outsider)
        self.expect(404, 'POST', '/jobs/' + jobs[0]['id'] + '/cancel', actor=self.outsider)
        self.expect(404, 'GET', '/runs/' + jobs[0]['runId'] + '/manifest', actor=self.outsider)
        self.expect(204, 'PUT', f'/projects/{self.project}/members/{self.reviewer_id}', {'role': 'reviewer'})
        self.expect(403, 'POST', '/analysis/runs', self.request, self.reviewer, {'Idempotency-Key': uuid.uuid4().hex})
        self.expect(403, 'POST', '/jobs/' + jobs[0]['id'] + '/cancel', actor=self.reviewer)
        self.expect(200, 'GET', '/jobs/' + jobs[0]['id'], actor=self.reviewer)
        self.expect(422, 'POST', '/analysis/runs', self.request)
        for change in [{'algorithmId': 'LST'}, {'config': {'cooling': 5}}, {'datasetIds': []}, {'datasetIds': [self.dataset]*2}, {'datasetIds': [None]}, {'datasetIds': [str(uuid.uuid4())]}, {'aoiVersionId': str(uuid.uuid4())}]:
            self.submit(request={**self.request, **change}, status=422)
        self.expect(400, 'GET', '/jobs?projectId=' + self.project + '&limit=101')
        self.assertEqual(internal('/claim', {'workerId': 'unauthorized'}, authorized=False)[0], 403)

    def test_02_competing_claims_cancellation_and_sse_replay(self):
        job = self.submit()
        with ThreadPoolExecutor(max_workers=4) as pool:
            claims = list(pool.map(lambda _: internal('/claim', {'workerId': 'competing-' + uuid.uuid4().hex}), range(4)))
        self.assertEqual(sorted(code for code, _ in claims), [200, 204, 204, 204])
        claim = next(body for code, body in claims if code == 200)
        self.assertEqual(claim['job']['id'], job['id'])
        self.update(claim, 'heartbeat', progress=20, phase='RUNNING')
        self.update(claim, 'heartbeat', status=422, progress=10, phase='RUNNING')
        cancelled = self.expect(200, 'POST', '/jobs/' + job['id'] + '/cancel')
        self.assertEqual(cancelled['state'], 'CANCELLED')
        self.update(claim, 'heartbeat', status=409, progress=30, phase='RUNNING')
        self.update(claim, 'publish', status=409)
        self.expect(409, 'GET', '/runs/' + job['runId'] + '/manifest')
        headers = {'Authorization': 'Bearer ' + self.planner}
        response = httpx.get(API + '/jobs/' + job['id'] + '/events', headers=headers)
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/event-stream', response.headers['content-type'])
        ids = [line[4:] for line in response.text.splitlines() if line.startswith('id: ')]
        self.assertEqual(len(ids), 4)
        response = httpx.get(API + '/jobs/' + job['id'] + '/events', headers={**headers, 'Last-Event-ID': ids[-1]})
        self.assertNotIn('event: progress', response.text)
        response = httpx.get(API + '/jobs/' + job['id'] + '/events', headers={'Authorization': 'Bearer ' + self.outsider})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.expect(200, 'POST', '/jobs/' + job['id'] + '/cancel')['state'], 'CANCELLED')

    def test_03_retry_expiry_stale_fencing_and_exhaustion(self):
        job = self.submit()
        first = self.claim()
        self.assertEqual(self.update(first, 'fail', errorCode='STORAGE_UNAVAILABLE', transientFailure=True)['state'], 'QUEUED')
        self.assertEqual(internal('/claim', {'workerId': 'backoff'})[0], 204)
        self.expedite(job['id'])
        second = self.claim()
        self.assertEqual(second['job']['attempt'], 2)
        self.assertNotEqual(first['leaseToken'], second['leaseToken'])
        self.update(first, 'publish', status=409)
        self.update(first, 'heartbeat', status=409, progress=1, phase='RUNNING')
        self.expedite(job['id'], expire=True)
        self.update(second, 'heartbeat', status=409, progress=1, phase='RUNNING')
        self.assertEqual(internal('/claim', {'workerId': 'reaper'})[0], 204)
        self.assertEqual(self.expect(200, 'GET', '/jobs/' + job['id'])['errorCode'], 'LEASE_EXPIRED')
        self.expedite(job['id'])
        third = self.claim()
        self.assertEqual(third['job']['attempt'], 3)
        self.assertEqual(self.update(third, 'fail', errorCode='STORAGE_UNAVAILABLE', transientFailure=True)['state'], 'FAILED')
        self.expedite(job['id'])
        self.assertEqual(internal('/claim', {'workerId': 'exhausted'})[0], 204)
        invalid = self.submit()
        self.assertEqual(self.update(self.claim(), 'fail', errorCode='INPUT_INVALID', transientFailure=True)['state'], 'FAILED')
        self.expect(409, 'GET', '/runs/' + invalid['runId'] + '/manifest')

    def test_04_atomic_byte_verified_publication_and_lineage(self):
        job = self.submit()
        claim = self.claim()
        self.update(claim, 'publish', status=409)
        self.update(claim, 'heartbeat', progress=90, phase='VALIDATING')
        self.update(claim, 'publish', status=503)
        self.expect(409, 'GET', '/runs/' + job['runId'] + '/manifest')
        self.stage(claim, '{}')
        self.update(claim, 'publish', status=503)
        self.expect(409, 'GET', '/runs/' + job['runId'] + '/manifest')
        self.stage(claim)
        published = self.update(claim, 'publish')
        self.assertEqual((published['state'], published['progress']), ('SUCCEEDED', 100))
        self.update(claim, 'publish', status=409)
        manifest = self.expect(200, 'GET', '/runs/' + job['runId'] + '/manifest')
        self.assertEqual(manifest, json.loads(claim['manifestBody']))
        self.assertEqual(manifest['inputs'][0]['sha256'], hashlib.sha256(self.original).hexdigest())
        self.assertEqual(manifest['inputs'][0]['profile']['unit'], 'K')
        self.assertEqual(manifest['dataMode'], 'SYNTHETIC')
        self.assertEqual(manifest['reviewStatus'], 'PENDING')
        self.assertNotIn('storageKey', json.dumps(manifest))
        with connection() as db:
            artifact = db.execute('SELECT sha256,byte_size FROM control.run_artifact WHERE run_id=%s', (job['runId'],)).fetchone()
            self.assertEqual(artifact, (hashlib.sha256(claim['manifestBody'].encode()).hexdigest(), len(claim['manifestBody'].encode())))

    def test_99_seed_interrupted_attempt_for_consumer_restart(self):
        job = self.submit(key='restart-acceptance-' + uuid.uuid4().hex)
        claim = self.claim()
        self.assertEqual(claim['job']['id'], job['id'])
        with connection() as db:
            db.execute("UPDATE control.job SET lease_until=now()+interval '15 seconds' WHERE id=%s", (job['id'],))
        self.jobs.clear()  # Keep this explicit fixture for the restarted real consumer.
        print('Seeded interrupted SYNTHETIC attempt for restart acceptance:', job['id'], flush=True)


class ConsumerAcceptance(JobFixture):
    def test_real_consumer_checks_bytes_and_publishes(self):
        job = self.submit()
        result = self.wait_terminal(job)
        self.assertEqual(result['state'], 'SUCCEEDED', result)
        self.expect(200, 'GET', '/runs/' + job['runId'] + '/manifest')

    def test_restarted_consumer_recovers_interrupted_attempt(self):
        with connection() as db:
            row = db.execute("SELECT id FROM control.job WHERE idempotency_key LIKE 'restart-acceptance-%%' ORDER BY created_at DESC LIMIT 1").fetchone()
        self.assertIsNotNone(row, 'Manual restart fixture must be seeded before starting the worker')
        # The fixture belongs to the same local planner, but a different synthetic project.
        job = {'id': str(row[0])}
        result = self.wait_terminal(job)
        self.assertEqual(result['state'], 'SUCCEEDED', result)
        self.assertEqual(result['attempt'], 2)
        self.expect(200, 'GET', '/runs/' + result['runId'] + '/manifest')


if __name__ == '__main__':
    mode = sys.argv.pop(1) if len(sys.argv) > 1 else 'manual'
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ConsumerAcceptance if mode == 'consumer' else ManualAcceptance)
    sys.exit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
