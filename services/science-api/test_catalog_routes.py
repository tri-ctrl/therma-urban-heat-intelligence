from fastapi.testclient import TestClient
from main import app
from test_catalog_validation import profile


def test_internal_upload_routes_require_explicit_service_identity(monkeypatch):
    monkeypatch.setenv('THERMA_INTERNAL_TOKEN','local-test-fixture')
    client=TestClient(app)
    assert client.post('/internal/catalog/profile',json=profile()).status_code==403
    assert client.post('/internal/catalog/profile',headers={'X-Therma-Service-Token':'wrong'},json=profile()).status_code==403
    response=client.post('/internal/catalog/profile',headers={'X-Therma-Service-Token':'local-test-fixture'},json=profile())
    assert response.status_code==200
    assert response.json()['acquiredAt']=='2026-07-01T08:00:00Z'


def test_internal_metadata_is_bounded_and_errors_do_not_expose_paths(monkeypatch):
    monkeypatch.setenv('THERMA_INTERNAL_TOKEN','local-test-fixture')
    client=TestClient(app)
    headers={'X-Therma-Service-Token':'local-test-fixture'}
    response=client.post('/internal/catalog/profile',headers=headers,content=b'x'*65537)
    assert response.status_code==413
    response=client.post('/internal/catalog/profile',headers=headers,json={'filename':'/etc/passwd'})
    assert response.status_code==422
    assert '/etc/passwd' not in response.text
