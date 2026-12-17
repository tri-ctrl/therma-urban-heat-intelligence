"""Exercise real local services; object contents are non-scientific test fixtures."""

import argparse
import os
import platform
import time
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit
import uuid

import httpx
import psycopg
from therma_runtime import check_postgres, check_redis, storage_client

ENDPOINTS = {
    "api": "http://api:8080/actuator/health/readiness",
    "science-api": "http://science-api:8000/ready",
    "science-worker": "http://science-worker:8002/ready",
    "tile-server": "http://tile-server:8001/ready",
    "web": "http://web/",
}
FAILURES = {
    "postgres": {"api", "science-api", "science-worker", "tile-server"},
    "redis": {"api", "science-api", "science-worker"},
    "seaweedfs": {"science-api", "science-worker", "tile-server"},
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def readiness(down=None):
    print("Container architecture:", platform.machine(), flush=True)
    deadline = time.monotonic() + 90
    expected_down = FAILURES.get(down, set())
    pending = dict(ENDPOINTS)
    with httpx.Client(timeout=8, trust_env=False) as client:
        while pending and time.monotonic() < deadline:
            for service, url in list(pending.items()):
                try:
                    response = client.get(url)
                    if response.status_code == (503 if service in expected_down else 200):
                        if service in {"science-api", "science-worker", "tile-server"}:
                            require(response.json()["functional_ready"] is False,
                                    "Infrastructure health must not claim scientific readiness")
                        del pending[service]
                except httpx.RequestError:
                    pass
            if pending:
                time.sleep(1)
    require(not pending, "Unexpected readiness state: " + ", ".join(pending))
    print("Readiness verified; unavailable dependency:", down or "none", flush=True)


def s3_roundtrip():
    client = storage_client()
    bucket = os.environ["S3_BUCKET"]
    key = f"infrastructure-tests/{uuid.uuid4()}.txt"
    body = b"THERMA infrastructure fixture; no scientific observations.\n"
    parameters = {"Bucket": bucket, "Key": key}
    with httpx.Client(timeout=10, trust_env=False) as http:
        try:
            unsigned = f"{os.environ['S3_ENDPOINT']}/{bucket}/{key}"
            require(http.get(unsigned).status_code == 403, "Unsigned access must be denied")
            put_url = client.generate_presigned_url("put_object", Params=parameters, ExpiresIn=60)
            require(http.put(put_url, content=body).status_code == 200, "Signed PUT failed")
            get_url = client.generate_presigned_url("get_object", Params=parameters, ExpiresIn=60)
            response = http.get(get_url)
            require(response.status_code == 200 and response.content == body, "Signed GET differs from fixture")
            parts = urlsplit(get_url)
            query = parse_qs(parts.query)
            signature = query["X-Amz-Signature"][0]
            query["X-Amz-Signature"] = [("0" if signature[0] != "0" else "1") + signature[1:]]
            tampered = urlunsplit(parts._replace(query=urlencode(query, doseq=True)))
            require(http.get(tampered).status_code == 403, "Tampered signature must be rejected")
            delete_url = client.generate_presigned_url("delete_object", Params=parameters, ExpiresIn=60)
            require(http.delete(delete_url).status_code == 204, "Signed DELETE failed")
            require(http.get(get_url).status_code == 404, "Deleted fixture is still readable")
        finally:
            # Only this invocation's random fixture key is removed, never datasets.
            client.delete_object(**parameters)
    print("S3 signed PUT/GET/DELETE, unsigned and tampered request rejection passed.", flush=True)


def connection():
    return psycopg.connect(host=os.environ["POSTGRES_HOST"], dbname=os.environ["POSTGRES_DB"],
                           user=os.environ["POSTGRES_USER"], password=os.environ["POSTGRES_PASSWORD"],
                           connect_timeout=3)


def persistence(action, marker):
    uuid.UUID(marker)
    client = storage_client()
    params = {"Bucket": os.environ["S3_BUCKET"], "Key": f"infrastructure-tests/persistence/{marker}"}
    with connection() as db:
        if action == "seed":
            db.execute("INSERT INTO therma.infrastructure_marker (id) VALUES (%s)", (marker,))
            client.put_object(**params, Body=marker.encode())
        elif action == "verify":
            require(db.execute("SELECT id FROM therma.infrastructure_marker WHERE id=%s", (marker,)).fetchone(),
                    "PostgreSQL fixture did not survive container recreation")
            require(client.get_object(**params)["Body"].read() == marker.encode(),
                    "S3 bytes/metadata did not survive container recreation")
        else:
            db.execute("DELETE FROM therma.infrastructure_marker WHERE id=%s", (marker,))
            client.delete_object(**params)
    print("Persistence fixture:", action, "passed", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expect-down", choices=list(FAILURES))
    parser.add_argument("--persistence", choices=["seed", "verify", "cleanup"])
    parser.add_argument("--marker")
    args = parser.parse_args()
    if args.persistence:
        require(args.marker, "A unique persistence marker is required")
        persistence(args.persistence, args.marker)
    else:
        readiness(args.expect_down)
        if not args.expect_down:
            check_postgres()
            check_redis()
            s3_roundtrip()
