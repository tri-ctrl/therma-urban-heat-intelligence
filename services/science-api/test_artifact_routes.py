"""Artifact verification uses exact private bytes and bounded, derived object keys."""
import hashlib
from io import BytesIO
import os
from unittest.mock import Mock, patch
from uuid import uuid4
from fastapi.testclient import TestClient
from main import app


def test_manifest_auth_checksum_size_and_path_guards():
    body = b'{"dataMode":"SYNTHETIC"}'
    request = {'projectId': str(uuid4()), 'runId': str(uuid4()), 'attemptId': str(uuid4()), 'sha256': hashlib.sha256(body).hexdigest(), 'byteSize': len(body)}
    storage = Mock()
    storage.get_object.side_effect = lambda **kwargs: {'Body': BytesIO(body)}
    with patch.dict(os.environ, THERMA_INTERNAL_TOKEN='fixture', S3_BUCKET='private'), patch('artifact_routes.storage_client', return_value=storage), TestClient(app) as http:
        assert http.post('/internal/artifacts/verify', json=request).status_code == 403
        headers = {'X-Therma-Service-Token': 'fixture'}
        assert http.post('/internal/artifacts/verify', json=request, headers=headers).json() == {'verified': True}
        assert storage.get_object.call_args.kwargs['Key'] == f"projects/{request['projectId']}/runs/{request['runId']}/attempts/{request['attemptId']}/manifest.json"
        for change in [{'sha256': '0'*64}, {'byteSize': 1}, {'byteSize': len(body)+1}]:
            assert http.post('/internal/artifacts/verify', json={**request, **change}, headers=headers).status_code == 422
        for change in [{'storageKey': '../outside'}, {'projectId': '../../outside'}, {'byteSize': 614401}]:
            assert http.post('/internal/artifacts/verify', json={**request, **change}, headers=headers).status_code == 422
        storage.get_object.side_effect = RuntimeError('SECRET connection string')
        response = http.post('/internal/artifacts/verify', json=request, headers=headers)
        assert response.status_code == 503 and 'SECRET' not in response.text


def test_catalogue_verifier_returns_only_reproduced_objects_and_fails_closed():
    import json
    body = json.dumps({'algorithm': {'id': 'URBAN_OBJECTS'}, 'result': {'assets': []}}).encode()
    request = {'projectId': str(uuid4()), 'runId': str(uuid4()), 'attemptId': str(uuid4()), 'sha256': hashlib.sha256(body).hexdigest(), 'byteSize': len(body)}
    storage = Mock(); storage.get_object.side_effect = lambda **kwargs: {'Body': BytesIO(body)}
    with patch.dict(os.environ, THERMA_INTERNAL_TOKEN='fixture', S3_BUCKET='private'), patch('artifact_routes.storage_client', return_value=storage), patch('urban_objects.verify_objects', return_value=[{'id': 'SYNTHETIC'}]) as reproduction, TestClient(app) as http:
        headers = {'X-Therma-Service-Token': 'fixture'}
        assert http.post('/internal/artifacts/verify', json=request, headers=headers).json() == {'verified': True, 'objects': [{'id': 'SYNTHETIC'}]}
        reproduction.side_effect = ValueError('Corrupt catalogue fixture')
        response = http.post('/internal/artifacts/verify', json=request, headers=headers)
        assert response.status_code == 503 and 'objects' not in response.json()
