import os
from unittest.mock import patch
from fastapi.testclient import TestClient
from main import app


def test_internal_solar_auth_contract_time_and_forged_evidence():
    body = {'timeUtc':'2003-10-17T19:30:30Z','latitude':39.742476,'longitude':-105.1786}
    with patch.dict(os.environ, THERMA_INTERNAL_TOKEN='SYNTHETIC-fixture'), TestClient(app) as c:
        assert c.post('/internal/solar/position', json=body).status_code == 403
        h = {'X-Therma-Service-Token':'SYNTHETIC-fixture'}
        p = c.post('/internal/solar/position', json=body, headers=h)
        assert p.status_code == 200 and p.json()['evidenceClass'] == 'MODELLED'
        for change in [{'timeUtc':'2003-10-17T19:30:30'}, {'latitude':91}, {'reviewStatus':'APPROVED'}, {'dsm':[[0]]}]:
            assert c.post('/internal/solar/position', json={**body, **change}, headers=h).status_code == 422


def test_private_shadow_path_rejects_anonymous_and_unbounded_inputs():
    with patch.dict(os.environ,THERMA_INTERNAL_TOKEN='SYNTHETIC-fixture'),TestClient(app) as c:
        assert c.post('/internal/solar/shadows',json={}).status_code==403
        h={'X-Therma-Service-Token':'SYNTHETIC-fixture'}
        assert c.post('/internal/solar/shadows',json={},headers=h).status_code==422
        assert c.post('/internal/solar/shadows',content=b' ' * 8388609,headers=h).status_code==413
