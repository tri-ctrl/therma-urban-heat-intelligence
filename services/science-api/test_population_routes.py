"""SYNTHETIC request fixtures; no real population values or source network calls."""
import json
import io
from unittest.mock import patch
from fastapi.testclient import TestClient
from population_main import app
from population_routes import Query
import pytest


def test_internal_population_routes_deny_anonymous(monkeypatch):
    monkeypatch.setenv('THERMA_INTERNAL_TOKEN', 'SYNTHETIC-private-token')
    with TestClient(app) as client:
        assert client.post('/internal/population/summary', json={}).status_code == 403
        assert client.post('/internal/population/verify', json={}).status_code == 403


def test_population_request_is_bounded_and_rejects_storage_urls():
    base = dict(projectId='11111111-1111-1111-1111-111111111111', asset={}, geometry={}, nativeWindow={})
    with pytest.raises(ValueError):Query(**base, storageUrl='https://SYNTHETIC.invalid')
    with pytest.raises(ValueError):Query(**base, thermal=[{}] * 2501)


def test_independent_population_reproduction_failure_denies_publication(monkeypatch):
    import population_routes
    monkeypatch.setenv('THERMA_INTERNAL_TOKEN', 'SYNTHETIC-private-token')
    monkeypatch.setenv('S3_BUCKET', 'SYNTHETIC-bucket')
    class Store:
        def get_object(self, **kwargs):return {'Body':io.BytesIO(b'{}')}
    monkeypatch.setattr(population_routes, 'storage_client', lambda:Store())
    monkeypatch.setattr(population_routes, 'verify', lambda request: {'verified':True})
    monkeypatch.setattr(population_routes, 'verify_population', lambda *args: (_ for _ in ()).throw(ValueError('SYNTHETIC altered population pixels')))
    with TestClient(app) as client:
        response=client.post('/internal/population/verify',headers={'X-Therma-Service-Token':'SYNTHETIC-private-token'},json={'projectId':'11111111-1111-1111-1111-111111111111','runId':'22222222-2222-2222-2222-222222222222','attemptId':'33333333-3333-3333-3333-333333333333','sha256':'a'*64,'byteSize':2})
        assert response.status_code==422
