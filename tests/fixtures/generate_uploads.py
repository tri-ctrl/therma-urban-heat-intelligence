"""Emit tiny SYNTHETIC format fixtures using the tested native Docker decoders.

Run via docker compose exec -T science-api python - < this file. Output is JSON
with base64 fixture bytes; these files are test inputs, never real observations.
"""
import base64
import json
from pathlib import Path
import tempfile
import zipfile
import numpy as np
import rasterio
from rasterio.transform import from_origin
import fiona

with tempfile.TemporaryDirectory() as directory:
    root=Path(directory)
    raster=root/'synthetic-100m.tif'
    with rasterio.open(raster,'w',driver='GTiff',width=2,height=2,count=1,dtype='float32',crs='EPSG:32640',transform=from_origin(450000,2700000,100,100),nodata=-9999) as target:
        target.write(np.array([[300,301],[302,-9999]],dtype='float32'),1)
        target.update_tags(DATA_MODE='SYNTHETIC',PURPOSE='Unit and integration fixture only')
    geometry={'type':'Polygon','coordinates':[[[54.4,24.4],[54.4,24.41],[54.41,24.41],[54.4,24.4]]]}
    for driver,suffix in [('GPKG','.gpkg'),('ESRI Shapefile','.shp')]:
        with fiona.open(root/('synthetic'+suffix),'w',driver=driver,crs='EPSG:4326',schema={'geometry':'Polygon','properties':{'height':'float'}}) as target:
            target.write({'geometry':geometry,'properties':{'height':0.0}})
    archive=root/'synthetic-shapefile.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as target:
        for suffix in ['.shp','.shx','.dbf','.prj','.cpg']:
            path=root/('synthetic'+suffix)
            if path.exists(): target.write(path,path.name)
    print(json.dumps({name:base64.b64encode((root/name).read_bytes()).decode() for name in ['synthetic-100m.tif','synthetic.gpkg','synthetic-shapefile.zip']}))
