"""Verify one bounded, attempt-scoped manifest; never accept storage URLs or keys."""
import hashlib
import os
import json
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from catalog_routes import service_identity
from therma_runtime import storage_client

router = APIRouter(prefix='/internal/artifacts', dependencies=[Depends(service_identity)])


class Verification(BaseModel):
    model_config = ConfigDict(extra='forbid')
    projectId: UUID
    runId: UUID
    attemptId: UUID
    sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    byteSize: int = Field(ge=1, le=614400)


@router.post('/verify')
def verify(request: Verification):
    key = f'projects/{request.projectId}/runs/{request.runId}/attempts/{request.attemptId}/manifest.json'
    objects = None
    try:
        response = storage_client().get_object(Bucket=os.environ['S3_BUCKET'], Key=key)
        digest = hashlib.sha256()
        size = 0
        data = bytearray()
        with response['Body'] as source:
            while chunk := source.read(65536):
                size += len(chunk)
                if size > request.byteSize:
                    raise HTTPException(422, 'Staged manifest exceeds expected bytes')
                digest.update(chunk)
                data.extend(chunk)
        if size != request.byteSize or digest.hexdigest() != request.sha256:
            raise HTTPException(422, 'Staged manifest checksum or size mismatch')
        try:
            manifest = json.loads(data)
        except (ValueError, UnicodeError):
            manifest = {}
        if manifest.get('algorithm', {}).get('id') in ['ACQUIRE','LANDSAT_LST','COG_PREPARE','VEGETATION','HOTSPOT_PERSISTENCE','URBAN_OBJECTS']:
            for asset in manifest['result']['assets']:
                sha = asset['sha256']
                if len(sha) != 64 or any(c not in '0123456789abcdef' for c in sha):
                    raise HTTPException(422, 'Invalid asset checksum')
                original = storage_client().get_object(Bucket=os.environ['S3_BUCKET'], Key=f'projects/{request.projectId}/acquired/{sha}')
                count, check = 0, hashlib.sha256()
                with original['Body'] as source:
                    while chunk := source.read(1024*1024):
                        count += len(chunk); check.update(chunk)
                        if count > asset['byteSize']:
                            raise HTTPException(422, 'Acquired asset exceeds expected bytes')
                if count != asset['byteSize'] or check.hexdigest() != sha:
                    raise HTTPException(422, 'Acquired asset failed storage verification')
        if manifest.get('algorithm', {}).get('id') == 'COG_PREPARE':
            from tile_verification import verify_tiles
            verify_tiles(storage_client(),os.environ['S3_BUCKET'],str(request.projectId),manifest)
        if manifest.get('algorithm', {}).get('id') == 'VEGETATION':
            from vegetation_verification import verify_vegetation
            verify_vegetation(storage_client(),os.environ['S3_BUCKET'],str(request.projectId),manifest)
        if manifest.get('algorithm', {}).get('id') == 'HOTSPOT_PERSISTENCE':
            from hotspot_job import verify_hotspots
            verify_hotspots(storage_client(),os.environ['S3_BUCKET'],str(request.projectId),manifest)
        if manifest.get('algorithm', {}).get('id') == 'URBAN_OBJECTS':
            from urban_objects import verify_objects
            objects = verify_objects(storage_client(),os.environ['S3_BUCKET'],str(request.projectId),manifest)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, 'Staged manifest unavailable')
    return {'verified': True, **({'objects': objects} if objects is not None else {})}
