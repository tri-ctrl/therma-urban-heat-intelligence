import os
from io import BytesIO
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from botocore.exceptions import ClientError
import pytest
import therma_runtime as runtime


def test_dependencies_fail_closed_and_recover_without_secret_disclosure():
    probe = Mock(side_effect=[RuntimeError("password=PRIVATE"), None])
    with patch.object(runtime, "check_storage", probe):
        app = runtime.create_app("test", ["storage"])
        with TestClient(app) as client:
            failed = client.get("/ready")
            assert failed.status_code == 503
            assert "PRIVATE" not in failed.text
            assert failed.json()["components"] == {"storage": "down"}
            assert client.get("/health").status_code == 200
            recovered = client.get("/ready")
            assert recovered.status_code == 200
            assert recovered.json()["infrastructure_ready"] is True
            assert recovered.json()["functional_ready"] is False


@pytest.mark.parametrize("status", [403, 500])
def test_bucket_init_does_not_ignore_authentication_or_server_failure(status):
    client = Mock()
    client.head_bucket.side_effect = ClientError({"ResponseMetadata": {"HTTPStatusCode": status}}, "HeadBucket")
    with patch.object(runtime, "storage_client", return_value=client), patch.dict(os.environ, S3_BUCKET="test"):
        with pytest.raises(ClientError):
            runtime.initialize_bucket()
    client.create_bucket.assert_not_called()


def test_missing_bucket_is_initialized_and_rechecked():
    client = Mock()
    client.head_bucket.side_effect = [ClientError({"ResponseMetadata": {"HTTPStatusCode": 404}}, "HeadBucket"), None]
    client.get_object.return_value = {"Body": BytesIO(b"THERMA local storage readiness fixture; no scientific observations.")}
    with patch.object(runtime, "storage_client", return_value=client), patch.dict(os.environ, S3_BUCKET="test"):
        runtime.initialize_bucket()
    client.create_bucket.assert_called_once_with(Bucket="test")
    assert client.head_bucket.call_count == 2
    client.put_object.assert_called_once()
    client.delete_object.assert_called_once()
