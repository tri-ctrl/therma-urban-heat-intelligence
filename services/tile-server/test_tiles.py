"""Tile boundary and privacy regressions; synthetic format tests are not science."""
import os
from unittest.mock import patch
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from main import app,coordinates


def test_direct_tiles_require_service_identity_and_do_not_accept_urls():
    with patch.dict(os.environ,THERMA_INTERNAL_TOKEN='SYNTHETIC-test-only'),TestClient(app) as client:
        assert client.get('/vector/0/0/0?projectId=00000000-0000-4000-8000-000000000001&runId=00000000-0000-4000-8000-000000000002').status_code==403
        assert client.get('/cog/tiles/WebMercatorQuad/0/0/0.png?projectId=00000000-0000-4000-8000-000000000001&runId=00000000-0000-4000-8000-000000000002').status_code==403
        assert client.get('/cog/tiles/WebMercatorQuad/0/0/0.png?url=http://secret').status_code==400
        assert client.get('/cog/info?url=http://secret').status_code==400
        assert client.get('/vegetation/0/0/0.png?projectId=00000000-0000-4000-8000-000000000001&runId=00000000-0000-4000-8000-000000000002').status_code==403
        assert client.get('/vegetation/0/0/0.png?url=http://secret').status_code==400
        assert not any('url' in route.path for route in app.routes)


def test_tile_limits():
    for values in [(-1,0,0),(19,0,0),(1,2,0),(1,0,2),(1,-1,0)]:
        with pytest.raises(HTTPException):coordinates(*values)
    coordinates(18,262143,262143)

def test_ndvi_palette_preserves_null_mask_and_valid_negative_zero_values():
    from io import BytesIO
    import numpy as np
    from rasterio.io import MemoryFile
    from rio_tiler.models import ImageData
    from main import ndvi_render
    image=ImageData(np.ma.array([[[-.5,0,.5,np.nan]]],mask=[[[False,False,False,True]]],dtype='float32'))
    with MemoryFile(ndvi_render(image)) as memory,memory.open() as raster:
        rgba=raster.read()
    assert rgba[3,0].tolist()==[255,255,255,0]
    assert len({tuple(rgba[:3,0,i]) for i in range(3)})==3
