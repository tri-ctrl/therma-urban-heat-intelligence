"""Private fixed-product analysis; callers never supply storage URLs or source bytes."""
import json
import os
import tempfile
from pathlib import Path
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
import rasterio
from catalog_routes import service_identity
from artifact_routes import Verification, verify
from population_source import verify_population, native_cells
from population_analysis import summarize
from therma_runtime import storage_client
from tile_verification import read_verified

router = APIRouter(prefix='/internal/population', dependencies=[Depends(service_identity)])


@router.post('/verify')
def verify_publication(request: Verification):
    verify(request)
    storage = storage_client(); bucket = os.environ['S3_BUCKET']
    key = f'projects/{request.projectId}/runs/{request.runId}/attempts/{request.attemptId}/manifest.json'
    try:
        response = storage.get_object(Bucket=bucket, Key=key)
        with response['Body'] as body:
            raw = body.read(request.byteSize + 1)
        if len(raw) != request.byteSize:
            raise ValueError('Manifest size changed')
        verify_population(storage, bucket, str(request.projectId), json.loads(raw))
    except Exception:
        raise HTTPException(422, 'Population reproduction failed')
    return {'verified': True}


class Query(BaseModel):
    model_config = ConfigDict(extra='forbid')
    projectId: UUID
    asset: dict
    geometry: dict
    thermal: list[dict] | None = Field(default=None, max_length=2500)
    nativeWindow: dict


@router.post('/summary')
def summary(request: Query):
    try:
        raw = read_verified(storage_client(), os.environ['S3_BUCKET'], str(request.projectId), request.asset, 4*1024*1024)
        with tempfile.TemporaryDirectory(prefix='therma-population-query-') as directory:
            path = Path(directory) / 'native.tif'; path.write_bytes(raw)
            with rasterio.open(path) as src:
                if src.width * src.height > 2500 or str(src.crs) != 'EPSG:4326':
                    raise ValueError('Bounded native population source required')
                cells = native_cells(src.read(1, masked=True), src.transform, request.nativeWindow['rowOffset'], request.nativeWindow['colOffset'])
        return summarize(cells, request.geometry, request.thermal)
    except ValueError as error:
        raise HTTPException(422, str(error))
    except Exception:
        raise HTTPException(503, 'Population source unavailable')
