"""Private TiTiler COG and PostGIS MVT service behind control-plane authorization."""
import hmac
import logging
import os
from uuid import UUID
from fastapi import Depends, HTTPException, Request
from fastapi.responses import Response, JSONResponse
import psycopg
from psycopg.rows import dict_row
from titiler.core.factory import TilerFactory
from titiler.core.dependencies import ImageRenderingParams
from rio_tiler.errors import TileOutsideBounds
from rio_tiler.utils import render
import numpy as np
from rasterio.session import AWSSession
from rio_tiler.io import COGReader
import rasterio
from therma_runtime import create_app

app=create_app('tile-server',['postgres','storage'],capabilities=['scoped-cog','postgis-mvt'])


def identity(request:Request):
    expected=os.environ.get('THERMA_INTERNAL_TOKEN','')
    if not expected or not hmac.compare_digest(request.headers.get('X-Therma-Service-Token',''),expected):
        raise HTTPException(403,'Internal service authentication required')


def connect():
    return psycopg.connect(host=os.environ['POSTGRES_HOST'],port=os.environ.get('POSTGRES_PORT','5432'),
        dbname=os.environ['POSTGRES_DB'],user=os.environ['POSTGRES_USER'],password=os.environ['POSTGRES_PASSWORD'],
        connect_timeout=2,options='-c statement_timeout=5000',row_factory=dict_row)


def coordinates(z:int,x:int,y:int):
    if not 0<=z<=18 or not 0<=x<2**z or not 0<=y<2**z:raise HTTPException(400,'Invalid tile coordinates')


def path(projectId:UUID,runId:UUID,z:int,x:int,y:int,_=Depends(identity)):
    coordinates(z,x,y)
    with connect() as db:
        record=db.execute("""SELECT a.sha256 FROM therma.acquired_asset a JOIN control.job j ON j.run_id=a.run_id
            WHERE a.project_id=%s AND a.run_id=%s AND a.provider='COG' AND a.asset_name='surface-temperature-c-cog.tif'
            AND j.state='SUCCEEDED'""",(projectId,runId)).fetchone()
    if not record:raise HTTPException(404,'Published COG not found')
    return f"s3://{os.environ['S3_BUCKET']}/projects/{projectId}/acquired/{record['sha256']}"


def environment():
    endpoint=os.environ['S3_ENDPOINT'].removeprefix('http://')
    return {'session':AWSSession(aws_access_key_id=os.environ['S3_ACCESS_KEY'],aws_secret_access_key=os.environ['S3_SECRET_KEY'],region_name='us-east-1'),
            'AWS_S3_ENDPOINT':endpoint,'AWS_HTTPS':'NO','AWS_VIRTUAL_HOSTING':'FALSE','AWS_REGION':'us-east-1',
            'GDAL_DISABLE_READDIR_ON_OPEN':'EMPTY_DIR','GDAL_CACHEMAX':32*1024*1024,'GDAL_NUM_THREADS':'1',
            'CPL_VSIL_CURL_CACHE_SIZE':0,'VSI_CACHE':False,'GDAL_HTTP_TIMEOUT':'10','GDAL_HTTP_MAX_RETRY':'0'}


def fixed_render(image,**kwargs):
    # Fixed 20–65 °C legend. Alpha retains scientific nodata; nearest display avoids invented detail.
    with np.errstate(invalid='ignore'):
        image.rescale([(20,65)])
    stops=[(36,90,70),(217,207,115),(181,61,46)]
    cmap={i:tuple(round(stops[min(1,i//128)][k]+(stops[min(2,i//128+1)][k]-stops[min(1,i//128)][k])*((i%128)/127)) for k in range(3))+(255,) for i in range(256)}
    return render(image.data,mask=image.mask,colormap=cmap,img_format='PNG'),'image/png'

factory=TilerFactory(path_dependency=path,environment_dependency=environment,render_func=fixed_render,
                     add_preview=False,add_part=False,add_viewer=False)
# Do not expose TiTiler arbitrary URL, statistics, expressions or other query surfaces.
factory.router.routes=[route for route in factory.router.routes if route.path=='/tiles/{tileMatrixSetId}/{z}/{x}/{y}.{format}']
app.include_router(factory.router,prefix='/cog')

@app.middleware('http')
async def private_responses(request,call_next):
    if request.url.path.startswith(('/cog/','/vegetation/')):
        allowed={'projectId','runId'}
        if any(k not in allowed for k in request.query_params):return JSONResponse({'detail':'Unsupported tile parameter'},status_code=400)
        if (request.url.path.startswith('/cog/') and not request.url.path.startswith('/cog/tiles/WebMercatorQuad/')) or not request.url.path.endswith('.png'):
            return JSONResponse({'detail':'Unsupported tile format'},status_code=400)
    try:response=await call_next(request)
    except Exception as error:
        logging.getLogger('therma.tiles').warning('Tile request failed error_type=%s',type(error).__name__)
        return JSONResponse({'detail':'Tile service unavailable'},status_code=503,headers={'Cache-Control':'no-store'})
    response.headers['Cache-Control']='no-store';return response

@app.exception_handler(TileOutsideBounds)
async def outside(request,error):
    # A valid empty tile, with every pixel transparent, never a zero temperature.
    return Response(render(np.zeros((1,256,256),dtype='uint8'),mask=np.zeros((256,256),dtype='uint8'),img_format='PNG'),media_type='image/png')

def ndvi_render(image):
    with np.errstate(invalid='ignore'):image.rescale([(-1,1)])
    stops=[(138,68,42),(245,247,243),(36,90,70)]
    cmap={i:tuple(round(stops[min(1,i//128)][k]+(stops[min(2,i//128+1)][k]-stops[min(1,i//128)][k])*((i%128)/127)) for k in range(3))+(255,) for i in range(256)}
    return render(image.data,mask=image.mask,colormap=cmap,img_format='PNG')

@app.get('/vegetation/{z}/{x}/{y}.png',dependencies=[Depends(identity)])
def vegetation_tile(z:int,x:int,y:int,projectId:UUID,runId:UUID):
    coordinates(z,x,y)
    with connect() as db:
        record=db.execute("SELECT a.sha256 FROM therma.acquired_asset a JOIN control.job j ON j.run_id=a.run_id WHERE a.project_id=%s AND a.run_id=%s AND a.provider='VEGETATION' AND a.asset_name='ndvi-cog.tif' AND j.state='SUCCEEDED'",(projectId,runId)).fetchone()
    if not record:raise HTTPException(404,'Published NDVI COG not found')
    with rasterio.Env(**environment()):
        with COGReader(f"s3://{os.environ['S3_BUCKET']}/projects/{projectId}/acquired/{record['sha256']}") as src:
            data=ndvi_render(src.tile(x,y,z,tilesize=256,resampling_method='nearest'))
    return Response(data,media_type='image/png')

@app.get('/vector/{z}/{x}/{y}',dependencies=[Depends(identity)])
def vector(z:int,x:int,y:int,projectId:UUID,runId:UUID):
    coordinates(z,x,y)
    with connect() as db:
        exists=db.execute("SELECT r.algorithm_id FROM control.analysis_run r JOIN control.job j ON j.run_id=r.id WHERE r.id=%s AND r.project_id=%s AND r.algorithm_id IN ('COG_PREPARE','VEGETATION') AND j.state='SUCCEEDED'",(runId,projectId)).fetchone()
        if not exists:raise HTTPException(404,'Published tile run not found')
        field='ndvi' if exists['algorithm_id']=='VEGETATION' else 'surface_temperature_c'
        layer='vegetation_cells' if field=='ndvi' else 'lst_cells'
        record=db.execute(f"""WITH bounds AS (SELECT ST_TileEnvelope(%s,%s,%s) box), features AS (
            SELECT c.ordinal,c.cell_id,c.value AS {field},c.null_reason,c.valid_fraction,
              ST_AsMVTGeom(ST_Transform(ST_SimplifyPreserveTopology(c.geom,LEAST(10,156543.033928/POWER(2,%s)/8)),3857),bounds.box,4096,64,true) geom
            FROM therma.tile_cell c,bounds
            WHERE c.project_id=%s AND c.run_id=%s AND ST_Transform(c.geom,3857) && ST_Expand(bounds.box,(ST_XMax(bounds.box)-ST_XMin(bounds.box))*64/4096)
            ORDER BY c.ordinal)
            SELECT ST_AsMVT(features,%s,4096,'geom','ordinal') tile FROM features WHERE geom IS NOT NULL""",(z,x,y,z,projectId,runId,layer)).fetchone()
    data=bytes(record['tile'])
    if len(data)>2097152:raise HTTPException(413,'Tile exceeds byte limit')
    return Response(data,media_type='application/vnd.mapbox-vector-tile')
