"""Local research native population tiles on the retained private tile service."""
from main import app, identity, coordinates, connect, environment
import os
from uuid import UUID
from fastapi import Depends, HTTPException
from fastapi.responses import Response
import rasterio
from rio_tiler.io import COGReader
from rio_tiler.utils import render
import numpy as np

@app.get('/population/{kind}/{z}/{x}/{y}.png', dependencies=[Depends(identity)])
def population_tile(kind: str, z: int, x: int, y: int, projectId: UUID, runId: UUID):
    coordinates(z, x, y)
    if kind not in ('count', 'density'):
        raise HTTPException(404, 'Population display kind unavailable')
    name = 'population-count-cog.tif' if kind == 'count' else 'population-density-cog.tif'
    with connect() as db:
        record = db.execute("SELECT a.sha256 FROM therma.acquired_asset a JOIN control.job j ON j.run_id=a.run_id JOIN control.analysis_run r ON r.id=j.run_id JOIN control.project p ON p.id=r.project_id WHERE a.project_id=%s AND a.run_id=%s AND a.provider='POPULATION' AND a.asset_name=%s AND r.algorithm_id='POPULATION' AND p.data_mode='REAL' AND j.state='SUCCEEDED'", (projectId, runId, name)).fetchone()
    if not record:
        raise HTTPException(404, 'Published local research population COG unavailable')
    with rasterio.Env(**environment()):
        with COGReader(f"s3://{os.environ['S3_BUCKET']}/projects/{projectId}/acquired/{record['sha256']}") as src:
            image = src.tile(x, y, z, tilesize=256, resampling_method='nearest')
            with np.errstate(invalid='ignore'):
                image.rescale([(0, 10 if kind == 'count' else 1500)])
            cmap = {i: (round(240-205*i/255), round(249-110*i/255), round(248-95*i/255), 255) for i in range(256)}
            data = render(image.data, mask=image.mask, colormap=cmap, img_format='PNG')
    return Response(data, media_type='image/png', headers={'X-Therma-Use': 'LOCAL_RESEARCH_ONLY; REDISTRIBUTION_DISABLED'})
