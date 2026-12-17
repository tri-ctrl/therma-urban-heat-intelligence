import hashlib
from io import BytesIO
import json
import os
from unittest.mock import Mock, patch
from uuid import uuid4
import httpx
import pytest
from consumer import Consumer, InputInvalid, LeaseLost


def fixture():
    data = b'Explicit SYNTHETIC input fixture, no scientific observations.'
    job = {'id': str(uuid4()), 'projectId': str(uuid4()), 'runId': str(uuid4()), 'attempt': 1}
    manifest = {'dataMode': 'SYNTHETIC', 'algorithm': {'id': 'INPUT_AUDIT', 'version': '1.0.0'}, 'inputs': [{'datasetId': str(uuid4()), 'byteSize': len(data), 'sha256': hashlib.sha256(data).hexdigest()}]}
    return data, {'job': job, 'leaseToken': str(uuid4()), 'manifestBody': json.dumps(manifest)}


def test_worker_checks_originals_and_publishes_exact_fenced_manifest():
    data, claim = fixture()
    storage = Mock()
    storage.get_object.return_value = {'Body': BytesIO(data)}
    worker = Consumer(storage=storage)
    worker.post = Mock()
    with patch.dict(os.environ, S3_BUCKET='private'):
        worker.execute(claim)
    assert storage.put_object.call_args.kwargs['Body'] == claim['manifestBody'].encode()
    assert claim['leaseToken'] in storage.put_object.call_args.kwargs['Key']
    assert worker.post.call_args.args[0].endswith('/publish')
    assert worker.post.call_args.args[1] == {'leaseToken': claim['leaseToken']}
    worker.close()


@pytest.mark.parametrize('failure', ['checksum', 'storage', 'cancel', 'shutdown'])
def test_worker_never_publishes_invalid_failed_or_cancelled_attempt(failure):
    data, claim = fixture()
    storage = Mock()
    storage.get_object.return_value = {'Body': BytesIO(b'wrong bytes' if failure == 'checksum' else data)}
    if failure == 'storage':
        storage.get_object.side_effect = RuntimeError('SECRET storage error')
    worker = Consumer(storage=storage)
    worker.post = Mock(side_effect=LeaseLost if failure == 'cancel' else None)
    if failure == 'shutdown':
        worker.stop.set()
    with patch.dict(os.environ, S3_BUCKET='private'):
        worker.execute(claim)
    storage.put_object.assert_not_called()
    assert not any(c.args[0].endswith('/publish') for c in worker.post.call_args_list)
    if failure in ['checksum', 'storage']:
        assert worker.post.call_args.args[0].endswith('/fail')
        assert worker.post.call_args.args[1]['transientFailure'] is (failure == 'storage')
    worker.close()


def test_control_transport_is_bounded_and_fencing_is_terminal():
    def reply(request):
        if request.url.path == '/lost':
            return httpx.Response(409)
        return httpx.Response(200, content=b'x'*700001)
    worker = Consumer(client=httpx.Client(base_url='http://control', transport=httpx.MockTransport(reply)))
    with pytest.raises(LeaseLost): worker.post('/lost', {})
    with pytest.raises(InputInvalid): worker.post('/large', {})
    with pytest.raises(RuntimeError): worker.check()
    worker.close()


def test_cancellation_after_reading_original_stops_before_staging():
    data, claim = fixture()
    storage = Mock()
    storage.get_object.return_value = {'Body': BytesIO(data)}
    worker = Consumer(storage=storage)
    worker.post = Mock(side_effect=[None, LeaseLost()])
    with patch.dict(os.environ, S3_BUCKET='private'):
        worker.execute(claim)
    storage.get_object.assert_called_once()
    storage.put_object.assert_not_called()
    worker.close()
