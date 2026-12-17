"""Dependency probes only; readiness does not imply scientific functionality."""

from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import os
import uuid

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import psycopg
import redis
from redis.backoff import NoBackoff
from redis.retry import Retry


@lru_cache(maxsize=1)
def storage_client():
    return boto3.client(
        "s3", endpoint_url=os.environ["S3_ENDPOINT"],
        aws_access_key_id=os.environ["S3_ACCESS_KEY"],
        aws_secret_access_key=os.environ["S3_SECRET_KEY"], region_name="us-east-1",
        config=Config(signature_version="s3v4", connect_timeout=2, read_timeout=2,
                      retries={"total_max_attempts": 1}, s3={"addressing_style": "path"}),
    )


def check_postgres():
    with psycopg.connect(
        host=os.environ["POSTGRES_HOST"], port=int(os.environ.get("POSTGRES_PORT", "5432")),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"], password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=2, options="-c statement_timeout=2000 -c search_path=therma,public",
    ) as connection:
        connection.execute("SELECT PostGIS_Version()").fetchone()


def check_redis():
    with redis.Redis(host=os.environ["REDIS_HOST"], socket_connect_timeout=2,
                     socket_timeout=2, retry=Retry(NoBackoff(), 0)) as client:
        if not client.ping():
            raise RuntimeError("Redis did not acknowledge PING")


def check_storage():
    storage_client().head_bucket(Bucket=os.environ["S3_BUCKET"])


def initialize_bucket():
    client = storage_client()
    bucket = os.environ["S3_BUCKET"]
    try:
        client.head_bucket(Bucket=bucket)
    except ClientError as error:
        if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
        client.create_bucket(Bucket=bucket)
    client.head_bucket(Bucket=bucket)
    # Initial readiness must exercise allocation and bytes, not only metadata.
    parameters = {"Bucket": bucket, "Key": f"infrastructure-tests/init/{uuid.uuid4()}"}
    body = b"THERMA local storage readiness fixture; no scientific observations."
    try:
        client.put_object(**parameters, Body=body)
        if client.get_object(**parameters)["Body"].read() != body:
            raise RuntimeError("Storage readiness fixture bytes differ")
    finally:
        client.delete_object(**parameters)


def dependency_status(checks):
    def probe(item):
        name, check = item
        try:
            check()
            return name, "up"
        except Exception:
            # Public health responses never expose connection strings or secrets.
            return name, "down"
    with ThreadPoolExecutor(max_workers=max(1, len(checks))) as pool:
        return dict(pool.map(probe, checks.items()))


def create_app(service, dependencies, *, lifespan=None, extra_checks=None, capabilities=None):
    app = FastAPI(title=f"THERMA {service}", lifespan=lifespan)
    probes = {"postgres": check_postgres, "redis": check_redis, "storage": check_storage}

    @app.get("/health")
    def health():
        return {"status": "up", "service": service, "mode": "jobs" if capabilities else "scaffold", "functional_ready": False, **({"capabilities": capabilities} if capabilities else {})}

    @app.get("/ready")
    def ready():
        components = dependency_status({**{key: probes[key] for key in dependencies}, **(extra_checks or {})})
        is_ready = all(value == "up" for value in components.values())
        return JSONResponse(status_code=200 if is_ready else 503, content={
            "status": "up" if is_ready else "down", "service": service,
            "infrastructure_ready": is_ready, "functional_ready": False,
            "mode": "jobs" if capabilities else "scaffold", "components": components,
        })

    return app


if __name__ == "__main__":
    initialize_bucket()
    print("Authenticated local S3 bucket is ready.")
