"""Exercise the running OIDC issuer, API and PostGIS using isolated synthetic fixtures."""
import base64
from concurrent.futures import ThreadPoolExecutor
import json
import os
import unittest
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
import jsonschema

CONTRACT_PATH = Path("/app/openapi.json")
if not CONTRACT_PATH.exists():
    CONTRACT_PATH = Path(__file__).resolve().parents[2] / "packages/contracts/openapi.json"
CONTRACT = json.loads(CONTRACT_PATH.read_text())

API = os.environ.get('WORKSPACE_API_URL', 'http://api:8080/api/v1')
AUTH = os.environ.get('WORKSPACE_AUTH_URL', 'http://identity:8080/identity/realms/therma/protocol/openid-connect/token')


def call(method, path, token=None, body=None):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = urllib.request.Request(API + path, method=method, headers=headers,
                                     data=json.dumps(body).encode() if body is not None else None)
    try:
        response = urllib.request.urlopen(request, timeout=15)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        raw = response.read()
        return response.status, json.loads(raw) if raw else None


def token(user):
    data = urllib.parse.urlencode({'client_id': 'therma-integration', 'grant_type': 'password',
                                  'username': user, 'password': 'local-' + user + '-only'}).encode()
    with urllib.request.urlopen(urllib.request.Request(AUTH, data=data), timeout=15) as response:
        access = json.load(response)['access_token']
    claims = json.loads(base64.urlsafe_b64decode(access.split('.')[1] + '==='))
    return access, claims['sub']


class WorkspaceAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.planner, cls.planner_id = token('planner')
        cls.outsider, cls.outsider_id = token('outsider')
        cls.reviewer, cls.reviewer_id = token('reviewer')

    def expect(self, status, method, path, actor=None, body=None):
        actual, result = call(method, path, actor, body)
        self.assertEqual(actual, status, f'{method} {path}: expected {status}, got {actual}: {result}')
        if result is not None:
            schema = 'Problem' if status >= 400 else ('AoiPage' if 'items' in result and '/aois' in path else 'ProjectPage' if 'items' in result else 'AoiVersion' if 'aoiId' in result else 'Project')
            jsonschema.validate(result, {'$ref': '#/components/schemas/' + schema, 'components': CONTRACT['components']}, format_checker=jsonschema.FormatChecker())
        return result

    def project(self, actor=None):
        return self.expect(201, 'POST', '/projects', actor or self.planner,
                           {'name': 'Integration fixture ' + uuid.uuid4().hex, 'dataMode': 'SYNTHETIC'})['id']

    @staticmethod
    def geometry():
        return {'type': 'Polygon', 'coordinates': [[[54.4,24.4],[54.41,24.4],[54.41,24.41],[54.4,24.41],[54.4,24.4]]]}

    def test_01_authentication_and_project_isolation(self):
        self.expect(401, 'GET', '/projects')
        self.expect(401, 'GET', '/projects', 'forged-token')
        self.expect(403, 'POST', '/projects', self.reviewer, {'name': 'Denied', 'dataMode': 'REAL'})
        project = self.project()
        self.expect(404, 'GET', '/projects/' + project, self.outsider)
        self.expect(404, 'GET', '/projects/' + project + '/aois', self.outsider)
        listed = self.expect(200, 'GET', '/projects', self.outsider)
        self.assertNotIn(project, [p['id'] for p in listed['items']])
        self.expect(204, 'PUT', f'/projects/{project}/members/{self.reviewer_id}', self.planner, {'role': 'reviewer'})
        self.expect(200, 'GET', '/projects/' + project, self.reviewer)
        self.expect(403, 'POST', f'/projects/{project}/aois', self.reviewer, {'name': 'Denied', 'geometry': self.geometry()})
        self.expect(403, 'PUT', f'/projects/{project}/members/{self.outsider_id}', self.reviewer, {'role': 'admin'})
        self.expect(204, 'PUT', f'/projects/{project}/members/{self.outsider_id}', self.planner, {'role': 'reviewer'})
        self.expect(403, 'POST', f'/projects/{project}/aois', self.outsider, {'name': 'Denied', 'geometry': self.geometry()})
        self.expect(409, 'PUT', f'/projects/{project}/members/{self.planner_id}', self.planner, {'role': 'reviewer'})

    def test_02_geometry_validation(self):
        project = self.project()
        path = f'/projects/{project}/aois'
        geometries = [None, {'type':'Point','coordinates':[54,24]},
            {'type':'Polygon','coordinates':[[[54,24],[55,24],[55,25],[54,25]]]},
            {'type':'Polygon','coordinates':[[[54.4,24.4],[54.41,24.41],[54.41,24.4],[54.4,24.41],[54.4,24.4]]]},
            {'type':'Polygon','coordinates':[[[54,24],[54,24],[54,24],[54,24]]]},
            {'type':'Polygon','coordinates':[[[181,24],[55,24],[55,25],[181,24]]]},
            {'type':'Polygon','coordinates':[[[54,24,0],[55,24],[55,25],[54,24,0]]]},
            {'type':'Polygon','coordinates':[[[54,24],[55,24],[55,25],[54,25],[54,24]]]},
            {'type':'Polygon','coordinates':[self.geometry()['coordinates'][0], [[54.5,24.5],[54.51,24.5],[54.51,24.51],[54.5,24.5]]]},
            {'type':'MultiPolygon','coordinates':[self.geometry()['coordinates'], self.geometry()['coordinates']]},
            {'type':'Polygon','coordinates':[[[54,24]] * 10001]}]
        for geometry in geometries:
            with self.subTest(kind=geometry and geometry['type']):
                self.expect(422, 'POST', path, self.planner, {'name':'Invalid fixture','geometry':geometry})
        self.expect(400, 'POST', path, self.planner, {'name':'Invalid','geometry':self.geometry(),'unexpected':True})
        self.expect(413, 'POST', path, self.planner, {'name':'x'*1048577,'geometry':self.geometry()})
        valid = self.expect(201, 'POST', path, self.planner, {'name':'MultiPolygon fixture','geometry':{'type':'MultiPolygon','coordinates':[self.geometry()['coordinates']]}})
        self.assertEqual(valid['geometry']['type'], 'MultiPolygon')
        self.expect(204, 'DELETE', path + '/' + valid['aoiId'], self.planner)

    def test_03_crud_versions_conflicts_and_archive(self):
        project = self.project()
        foreign_project = self.project(self.outsider)
        path = f'/projects/{project}/aois'
        request = {'name':'Synthetic polygon', 'geometry':self.geometry()}
        original = self.expect(201, 'POST', path, self.planner, request)
        self.assertEqual(set(original), {'id','aoiId','projectId','name','version','geometry','createdAt','archived'})
        self.assertEqual(original['geometry'], request['geometry'])
        self.assertEqual(original['version'], 1)
        self.assertTrue(original['createdAt'].endswith('Z'))
        self.expect(404, 'GET', f'/projects/{foreign_project}/aois/' + original['aoiId'], self.outsider)
        self.expect(404, 'POST', f'/projects/{foreign_project}/aois', self.outsider, {**request,'predecessorVersionId':original['id']})
        update = {**request, 'name':'Updated polygon', 'predecessorVersionId': original['id']}
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(lambda _: call('POST', path, self.planner, update), range(2)))
        self.assertEqual(sorted(status for status, _ in responses), [201, 409])
        latest = next(body for status, body in responses if status == 201)
        self.assertEqual(latest['aoiId'], original['aoiId'])
        self.assertEqual(latest['version'], 2)
        self.assertNotEqual(latest['id'], original['id'])
        self.assertEqual(self.expect(200, 'GET', path + '/' + latest['aoiId'], self.planner), latest)
        self.expect(409, 'POST', path, self.planner, update)
        second = self.expect(201, 'POST', path, self.planner, request)
        first_page = self.expect(200, 'GET', path+'?limit=1', self.planner)
        next_page = self.expect(200, 'GET', path+'?limit=1&cursor='+first_page['nextCursor'], self.planner)
        self.assertEqual({first_page['items'][0]['aoiId'], next_page['items'][0]['aoiId']}, {latest['aoiId'], second['aoiId']})
        self.expect(400, 'GET', path+'?limit=101', self.planner)
        self.expect(400, 'GET', path+'?cursor=invalid', self.planner)
        self.expect(204, 'DELETE', path + '/' + latest['aoiId'], self.planner)
        archived = self.expect(200, 'GET', path + '/' + latest['aoiId'], self.planner)
        self.assertTrue(archived['archived'])
        self.expect(409, 'POST', path, self.planner, {**request,'predecessorVersionId':latest['id']})
        self.assertEqual([a['aoiId'] for a in self.expect(200,'GET',path,self.planner)['items']], [second['aoiId']])
        self.expect(204, 'DELETE', path + '/' + second['aoiId'], self.planner)
        # Verify immutable versions and audit records in the real control schema when run inside Compose.
        if os.environ.get('POSTGRES_HOST'):
            import psycopg
            with psycopg.connect(host=os.environ['POSTGRES_HOST'], dbname=os.environ['POSTGRES_DB'], user=os.environ['POSTGRES_USER'], password=os.environ['POSTGRES_PASSWORD']) as conn:
                self.assertEqual(conn.execute('SELECT count(*) FROM control.aoi_version WHERE aoi_id=%s',(original['aoiId'],)).fetchone()[0], 2)
                self.assertEqual(conn.execute('SELECT name FROM control.aoi_version WHERE id=%s',(original['id'],)).fetchone()[0], original['name'])
                self.assertGreaterEqual(conn.execute('SELECT count(*) FROM control.audit_event WHERE project_id=%s',(project,)).fetchone()[0], 6)


if __name__ == '__main__':
    unittest.main(verbosity=2)
