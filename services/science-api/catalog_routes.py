"""Private upload transport. Java owns identity, membership and catalogue state."""
import asyncio
import hashlib
import hmac
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import UUID
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from therma_runtime import storage_client
from catalog_validation import MAX_BYTES, InputRejected, validate_profile

router = APIRouter(prefix='/internal/catalog')
# Bound concurrent uploads/inspectors independently of HTTP worker concurrency.
slots = asyncio.Semaphore(1)


def service_identity(x_therma_service_token: str = Header(default='')):
    expected = os.environ.get('THERMA_INTERNAL_TOKEN', '')
    if not expected or not hmac.compare_digest(expected, x_therma_service_token):
        raise HTTPException(403, 'Internal service authentication required')


async def bounded_metadata(request):
    data=bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data)>65536:
            raise HTTPException(413,'Metadata exceeds 64 KiB')
    return bytes(data)


def key(project: UUID, dataset: UUID):
    return f'projects/{project}/datasets/{dataset}/original'


@router.post('/profile', dependencies=[Depends(service_identity)])
async def profile(request: Request):
    raw = await bounded_metadata(request)
    try:
        return validate_profile(json.loads(raw))
    except (InputRejected, ValueError, TypeError):
        raise HTTPException(422, 'Explicit valid metadata and mapping are required')


@router.put('/{project}/{dataset}/content', dependencies=[Depends(service_identity)])
async def content(project: UUID, dataset: UUID, request: Request, x_content_sha256: str = Header(), x_content_bytes: int = Header()):
    if not 0<x_content_bytes<=MAX_BYTES or len(x_content_sha256)!=64:
        raise HTTPException(422,'Invalid expected content size or checksum')
    async with slots:
        with tempfile.TemporaryDirectory(prefix='therma-upload-') as temporary:
            path=Path(temporary)/'original'
            digest=hashlib.sha256(); size=0
            with path.open('wb') as output:
                async for chunk in request.stream():
                    size+=len(chunk)
                    if size>MAX_BYTES or size>x_content_bytes:
                        raise HTTPException(413,'Upload exceeds its declared limit')
                    digest.update(chunk); output.write(chunk)
            if size!=x_content_bytes or not hmac.compare_digest(digest.hexdigest(),x_content_sha256):
                raise HTTPException(422,'Uploaded bytes do not match declared size and SHA-256')
            def store():
                client=storage_client()
                with path.open('rb') as stream:
                    client.put_object(Bucket=os.environ['S3_BUCKET'],Key=key(project,dataset),Body=stream,ContentLength=size,ContentType='application/octet-stream')
            try:
                await run_in_threadpool(store)
            except Exception:
                raise HTTPException(503,'Private upload storage unavailable')
    return {'sha256':digest.hexdigest(),'byteSize':size}


@router.post('/{project}/{dataset}/inspect', dependencies=[Depends(service_identity)])
async def inspect(project: UUID, dataset: UUID, request: Request):
    raw=await bounded_metadata(request)
    try:
        body=json.loads(raw)
        metadata=validate_profile(body['profile'])
        filename=body['filename']
    except (ValueError, TypeError, KeyError):
        raise HTTPException(422,'Invalid inspection request')
    async with slots:
        return await run_in_threadpool(inspect_stored,project,dataset,metadata,filename,body['sha256'],body['byteSize'])


def inspect_stored(project,dataset,metadata,filename,sha256,byte_size):
    with tempfile.TemporaryDirectory(prefix='therma-inspection-') as temporary:
        path=Path(temporary)/'original'
        profile_path=Path(temporary)/'profile.json'
        output=Path(temporary)/'result.json'
        try:
            response=storage_client().get_object(Bucket=os.environ['S3_BUCKET'],Key=key(project,dataset))
            size=0; digest=hashlib.sha256()
            with path.open('wb') as target, response['Body'] as source:
                while chunk:=source.read(65536):
                    size+=len(chunk)
                    if size>MAX_BYTES or size>byte_size:
                        raise HTTPException(422,'Stored content exceeds the declared limit')
                    digest.update(chunk); target.write(chunk)
            if size!=byte_size or digest.hexdigest()!=sha256:
                raise HTTPException(422,'Stored original failed checksum verification')
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(503,'Private original unavailable')
        profile_path.write_text(json.dumps(metadata))
        try:
            process=subprocess.run([sys.executable,'catalog_inspect_process.py',str(path),filename,str(profile_path),str(output)],timeout=25,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False,env={'PATH':os.environ.get('PATH','/usr/local/bin:/usr/bin'),'OPENBLAS_NUM_THREADS':'1','GDAL_NUM_THREADS':'1','HOME':temporary})
        except subprocess.TimeoutExpired:
            return {'structuralStatus':'REJECTED','failureReason':'Structural inspection exceeded the 25 second resource limit'}
        if process.returncode!=0 or not output.exists() or output.stat().st_size>65536:
            return {'structuralStatus':'REJECTED','failureReason':'Input could not be inspected within decoder resource limits'}
        return json.loads(output.read_text())
