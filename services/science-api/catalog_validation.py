"""Bounded structural inspection of user inputs; never scientific validation."""
from datetime import datetime, timezone
import csv
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile

VERSION = 'custom-input-inspector/1.0.0'
MAX_BYTES = 32 * 1024 * 1024
MAX_EXPANDED = 64 * 1024 * 1024
SEMANTICS = {'surface_temperature','air_temperature','humidity','wind_u','wind_v','radiation','elevation','canopy','land_cover','building_height','population_count','pedestrian_count'}


class InputRejected(ValueError):
    """An input cannot be safely interpreted using its declared metadata."""
    def __init__(self, message, repair_preview=None):
        super().__init__(message)
        self.repair_preview = repair_preview


def reject(message, repair_preview=None):
    raise InputRejected(message, repair_preview)


def timestamp(value):
    if not isinstance(value, str) or len(value) > 64:
        reject('A timezone-aware ISO timestamp is required.')
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        reject('A timezone-aware ISO timestamp is required.')
    if parsed.tzinfo is None:
        reject('Ambiguous timestamp: supply UTC Z or an explicit timezone offset.')
    return parsed.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate_profile(profile):
    required = {'semanticType','unit','crs','acquiredAt','scale','offset','nodata','nodataReason','license','accessClass','qaMapping','qaReason','mapping'}
    if not isinstance(profile, dict) or set(profile) != required:
        reject('Supply all mapping, units, CRS, timestamp, nodata, QA, licence and classification fields.')
    if not isinstance(profile['semanticType'], str) or profile['semanticType'] not in SEMANTICS:
        reject('Unsupported semantic type; LST and air temperature must remain separate.')
    for key, maximum in [('unit',40),('crs',200),('license',2000)]:
        if not isinstance(profile[key], str) or not profile[key].strip() or len(profile[key]) > maximum:
            reject('Invalid ' + key + ' metadata.')
    if not re.fullmatch(r'EPSG:[1-9][0-9]{3,5}',profile['crs']):
        reject('Source CRS must be an explicit EPSG code; remote CRS references are not allowed.')
    if not isinstance(profile['accessClass'], str) or profile['accessClass'] not in {'PUBLIC','INTERNAL','RESTRICTED'}:
        reject('Choose PUBLIC, INTERNAL or RESTRICTED access classification.')
    for key in ['scale','offset']:
        if not finite(profile[key]):
            reject('Scale and offset must be explicit finite numbers.')
    if profile['scale'] == 0:
        reject('Scale must not be zero.')
    if profile['nodata'] is not None and not finite(profile['nodata']):
        reject('Nodata must be a finite number or null with a reason.')
    if profile['nodata'] is None and (not isinstance(profile['nodataReason'], str) or not profile['nodataReason'].strip()):
        reject('Null nodata requires a reason; missing is never implicitly zero.')
    if not isinstance(profile['qaMapping'], dict) or len(profile['qaMapping']) > 100 or len(json.dumps(profile['qaMapping'])) > 8192:
        reject('QA mapping must be an explicit bounded object.')
    if not profile['qaMapping'] and (not isinstance(profile['qaReason'], str) or not profile['qaReason'].strip()):
        reject('An absent QA mapping requires a reason.')
    if not isinstance(profile['mapping'], dict) or len(profile['mapping']) > 16 or len(json.dumps(profile['mapping'])) > 4096:
        reject('Invalid field/band mapping.')
    result = dict(profile)
    result['acquiredAt'] = timestamp(profile['acquiredAt'])
    return result


def safe_shapefile_archive(path, target):
    """Inspect all central-directory entries before extracting any member."""
    allowed = {'.shp','.shx','.dbf','.prj','.cpg'}
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if not 3 <= len(members) <= 10:
            reject('Shapefile archive must contain 3–10 flat component files.')
        names = set()
        expanded = 0
        for entry in members:
            name = entry.filename
            pure = PurePosixPath(name)
            mode = entry.external_attr >> 16
            if (not name or len(name) > 160 or '\\' in name or ':' in name or '\x00' in name or
                len(pure.parts) != 1 or pure.is_absolute() or pure.name in {'.','..'} or
                not re.fullmatch(r'[A-Za-z0-9_. -]+', name) or stat.S_ISLNK(mode) or
                (stat.S_IFMT(mode) not in (0, stat.S_IFREG)) or entry.flag_bits & 1 or entry.is_dir()):
                reject('Unsafe archive path, link, device, encrypted or nested member.')
            if name.lower() in names or pure.suffix.lower() not in allowed:
                reject('Duplicate or unsupported shapefile archive member.')
            if entry.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
                reject('Unsupported archive compression.')
            names.add(name.lower())
            expanded += entry.file_size
            if expanded > MAX_EXPANDED or entry.file_size > MAX_BYTES or entry.file_size / max(entry.compress_size,1) > 100:
                reject('Archive decompression quota exceeded.')
        stems = {PurePosixPath(name).stem for name in names}
        suffixes = {PurePosixPath(name).suffix for name in names}
        if len(stems) != 1 or not {'.shp','.shx','.dbf','.prj'}.issubset(suffixes):
            reject('One shapefile with SHP, SHX, DBF and explicit PRJ is required.')
        for entry in members:
            destination = Path(target) / entry.filename
            with archive.open(entry) as source, destination.open('xb') as output:
                written = 0
                while chunk := source.read(65536):
                    written += len(chunk)
                    if written > entry.file_size or written > MAX_BYTES:
                        reject('Archive content exceeded declared size.')
                    output.write(chunk)
        return next(Path(target).glob('*.shp'), next((p for p in Path(target).iterdir() if p.suffix.lower()=='.shp'), None))


def numeric(value, nodata):
    if value is None or value == '' or (nodata is not None and value == nodata):
        return {'rawValue': None, 'missingReason': 'Declared nodata or empty field'}
    try:
        value = float(value)
    except (TypeError, ValueError):
        reject('Mapped values must be numeric or declared nodata.')
    if not math.isfinite(value):
        reject('Mapped values must be finite or declared nodata.')
    if nodata is not None and value == nodata:
        return {'rawValue': None, 'missingReason': 'Declared nodata'}
    return {'rawValue': value, 'missingReason': None}


def inspect_csv(path, profile):
    from rasterio.crs import CRS
    mapping = profile['mapping']
    if not {'valueColumn','timestampColumn'}.issubset(mapping) or not ({'longitudeColumn','latitudeColumn'}.issubset(mapping) or 'stationIdColumn' in mapping):
        reject('CSV needs value, timezone-aware timestamp and coordinates or station ID mappings.')
    crs = CRS.from_user_input(profile['crs'])
    if 'longitudeColumn' in mapping and crs != CRS.from_epsg(4326):
        reject('CSV longitude/latitude coordinates require EPSG:4326.')
    csv.field_size_limit(8192)
    count, missing, minimum, maximum, earliest, latest = 0, 0, None, None, None, None
    preview = []
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        columns = reader.fieldnames
        if not columns or len(columns) > 100 or len(set(columns)) != len(columns) or any(not c for c in columns):
            reject('CSV requires 1–100 unique named columns.')
        mapped = [mapping[k] for k in ['valueColumn','timestampColumn','longitudeColumn','latitudeColumn','stationIdColumn'] if k in mapping]
        if any(not isinstance(c,str) or c not in columns for c in mapped):
            reject('Mapped CSV columns are unavailable.')
        for row in reader:
            count += 1
            if count > 100000 or None in row or any(v is None for v in row.values()):
                reject('CSV record count or column shape exceeds limits.')
            time = timestamp(row[mapping['timestampColumn']])
            instant=datetime.fromisoformat(time.replace('Z','+00:00'))
            earliest = min(earliest,instant) if earliest else instant
            latest = max(latest,instant) if latest else instant
            if 'longitudeColumn' in mapping:
                try:
                    longitude, latitude = float(row[mapping['longitudeColumn']]), float(row[mapping['latitudeColumn']])
                except ValueError:
                    reject('CSV coordinates must be finite longitude/latitude.')
                if not math.isfinite(longitude) or not math.isfinite(latitude) or abs(longitude)>180 or abs(latitude)>90:
                    reject('CSV coordinates are outside WGS84 bounds.')
            elif not row[mapping['stationIdColumn']].strip():
                reject('Station IDs must be nonempty.')
            item = numeric(row[mapping['valueColumn']], profile['nodata'])
            value = item['rawValue']
            if value is None:
                missing += 1
            else:
                minimum = min(minimum,value) if minimum is not None else value
                maximum = max(maximum,value) if maximum is not None else value
            if len(preview) < 5:
                preview.append({**item,'timestamp':time})
    if not count:
        reject('CSV has no records.')
    return {'format':'CSV','recordCount':count,'columns':columns,'missingCount':missing,'rawRange':{'min':minimum,'max':maximum,'missingReason':'No valid values' if minimum is None else None},'timeRange':{'start':earliest.isoformat().replace('+00:00','Z'),'end':latest.isoformat().replace('+00:00','Z')},'preview':preview,'nativeResolution':None,'resolutionMissingReason':'Point/station records have no raster pixel resolution'}


def inspect_raster(path, profile):
    import numpy as np
    import rasterio
    from rasterio.crs import CRS
    from rasterio.windows import Window
    with rasterio.Env(GDAL_CACHEMAX=32*1024*1024, GDAL_NUM_THREADS='1', GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
        with rasterio.open(path, driver='GTiff') as dataset:
            band = profile['mapping'].get('band')
            if not isinstance(band,int) or isinstance(band,bool) or not 1 <= band <= dataset.count:
                reject('Choose an existing raster band explicitly.')
            if not dataset.crs or dataset.crs != CRS.from_user_input(profile['crs']):
                reject('Declared CRS must match embedded raster CRS.')
            if dataset.width*dataset.height*dataset.count > 100000000 or dataset.count > 32:
                reject('Raster pixel/band limit exceeded.')
            if dataset.transform.is_identity or not all(math.isfinite(v) for v in dataset.transform) or dataset.transform.determinant == 0:
                reject('Raster requires a finite georeferencing affine transform.')
            if not all(math.isfinite(v) for v in dataset.bounds):
                reject('Raster bounds must be finite.')
            block_y, block_x = dataset.block_shapes[band-1]
            if block_y*block_x*np.dtype(dataset.dtypes[band-1]).itemsize*dataset.count > 16*1024*1024:
                reject('Raster storage block exceeds the bounded decoder limit.')
            native_nodata = dataset.nodatavals[band-1]
            declared = profile['nodata']
            if native_nodata is not None and math.isfinite(native_nodata) and declared != native_nodata:
                reject('Declared nodata must match embedded raster nodata.')
            sample = dataset.read(band, window=Window(0,0,min(64,dataset.width),min(64,dataset.height)), masked=True)
            values = sample.compressed()
            if values.size and not np.isfinite(values).all():
                reject('Raster sample contains nonfinite values outside its nodata mask.')
            counts,edges=np.histogram(values,bins=min(8,max(1,values.size))) if values.size else ([],[])
            preview = [numeric(float(value),declared) for value in values[:5]]
            if not preview:
                preview = [{'rawValue':None,'missingReason':'No valid pixels in preview window'}]
            return {'format':'GeoTIFF','driver':dataset.driver,'width':dataset.width,'height':dataset.height,'bandCount':dataset.count,
                    'selectedBand':band,'nativeCrs':dataset.crs.to_string(),'nativeResolution':{'x':abs(dataset.res[0]),'y':abs(dataset.res[1]),'unit':'degree' if dataset.crs.is_geographic else dataset.crs.linear_units},
                    'affine':list(dataset.transform)[:6],'bounds':list(dataset.bounds),'nativeScale':dataset.scales[band-1],'nativeOffset':dataset.offsets[band-1],
                    'nativeNodata':float(native_nodata) if native_nodata is not None and math.isfinite(native_nodata) else None,'nodataMissingReason':'No finite embedded nodata' if native_nodata is None or not math.isfinite(native_nodata) else None,
                    'overviews':dataset.overviews(band),'maskFlags':[flag.name for flag in dataset.mask_flag_enums[band-1]],'previewValidPixels':int(values.size),'previewMissingPixels':int(sample.size-values.size),'sampleHistogram':{'counts':[int(v) for v in counts],'edges':[float(v) for v in edges],'scope':'Preview window only'},'previewWindow':{'column':0,'row':0,'width':min(64,dataset.width),'height':min(64,dataset.height)},'preview':preview}


def preflight_vector(path, driver):
    """Reject disguised network/virtual datasets before any GDAL enumeration."""
    path = Path(path)
    if driver == 'GeoJSON':
        if path.stat().st_size > 8*1024*1024:
            reject('GeoJSON exceeds the 8 MiB decoder limit.')
        document=json.loads(path.read_text(encoding='utf-8-sig'))
        if not isinstance(document,dict) or document.get('type')!='FeatureCollection' or not isinstance(document.get('features'),list) or len(document['features'])>100000:
            reject('Expected a bounded inline GeoJSON FeatureCollection.')
        crs=document.get('crs')
        if crs is not None:
            name=crs.get('properties',{}).get('name','') if isinstance(crs,dict) else ''
            if not isinstance(crs,dict) or crs.get('type')!='name' or not (re.fullmatch(r'(EPSG:|urn:ogc:def:crs:EPSG::)[0-9]+',name) or name=='urn:ogc:def:crs:OGC:1.3:CRS84'):
                reject('External GeoJSON CRS links are not supported.')
    elif driver == 'GPKG':
        import sqlite3
        with path.open('rb') as stream:
            header=stream.read(16)
        if header!=b'SQLite format 3\x00':
            reject('Expected a GeoPackage SQLite file.')
        with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) as database:
            database.execute('PRAGMA trusted_schema=OFF')
            if database.execute('PRAGMA application_id').fetchone()[0]!=0x47504B47:
                reject('Input is not an identified GeoPackage.')
    else:
        import struct
        with path.open('rb') as stream:
            header=stream.read(100)
        if len(header)!=100 or struct.unpack('>i',header[:4])[0]!=9994 or struct.unpack('<i',header[28:32])[0]!=1000:
            reject('Expected an ESRI shapefile header.')


def inspect_vector(path, profile, driver):
    import fiona
    with fiona.Env(OGR_GEOMETRY_ACCEPT_UNCLOSED_RING='NO', GDAL_NUM_THREADS='1'):
        return _inspect_vector(path,profile,driver)


def _inspect_vector(path, profile, driver):
    import fiona
    from rasterio.crs import CRS
    from shapely.geometry import shape
    preflight_vector(path,driver)
    mapping = profile['mapping']
    layers = fiona.listlayers(path)
    if len(layers)>20:
        reject('Vector layer limit exceeded.')
    layer = mapping.get('layer')
    if layer is None and len(layers) != 1:
        reject('Choose a vector layer explicitly.')
    if layer is not None and layer not in layers:
        reject('Selected vector layer is unavailable.')
    count, position_count = 0, 0
    with fiona.open(path, enabled_drivers=[driver], layer=layer or layers[0]) as source:
        if not source.crs or CRS.from_user_input(source.crs) != CRS.from_user_input(profile['crs']):
            reject('Declared CRS must match embedded vector CRS.')
        field = mapping.get('valueField')
        if not isinstance(field,str) or field not in source.schema['properties']:
            reject('Choose an existing vector value field explicitly.')
        preview = []
        for feature in source:
            count += 1
            if count > 100000 or feature.geometry is None:
                reject('Vector count exceeds limit or geometry is missing.')
            def positions(value):
                if not isinstance(value, (list,tuple)):
                    reject('Unsupported geometry coordinates.')
                if value and isinstance(value[0], (int,float)):
                    if len(value) < 2 or not all(math.isfinite(v) for v in value):
                        reject('Vector coordinates must be finite.')
                    return 1
                return sum(positions(part) for part in value)
            geometry_json = fiona.model.to_dict(feature.geometry)
            if geometry_json.get('type') not in {'Point','MultiPoint','LineString','MultiLineString','Polygon','MultiPolygon'}:
                reject('Separate unsupported geometry collections into explicit layers.')
            feature_positions = positions(geometry_json.get('coordinates', []))
            position_count += feature_positions
            if feature_positions > 10000 or position_count > 1000000:
                reject('Vector coordinate limit exceeded.')
            geometry = shape(feature.geometry)
            if geometry.is_empty:
                reject('Vector geometry is empty.')
            if not geometry.is_valid:
                import shapely
                from shapely.geometry import mapping as geometry_mapping
                proposal={'status':'PROPOSED_NOT_APPLIED','algorithm':'shapely.make_valid/'+shapely.__version__,'geometry':geometry_mapping(shapely.make_valid(geometry)),'originalGeometry':geometry_json,'requiresReview':True}
                reject('Vector topology failed. Original bytes retained; inspect the proposed repair before a separate reviewed upload.',proposal)
            item = numeric(feature.properties.get(field), profile['nodata'])
            if len(preview)<5:
                preview.append(item)
        if not count:
            reject('Vector has no features.')
        bounds = list(source.bounds)
        if not all(math.isfinite(v) for v in bounds):
            reject('Vector bounds must be finite.')
        if CRS.from_user_input(source.crs).to_epsg()==4326 and (abs(bounds[0])>180 or abs(bounds[2])>180 or abs(bounds[1])>90 or abs(bounds[3])>90):
            reject('Vector bounds are outside WGS84 longitude/latitude limits.')
        return {'format':driver,'layer':layer or layers[0],'layers':layers,'featureCount':count,'fields':list(source.schema['properties']),
                'geometryType':source.schema['geometry'],'nativeCrs':CRS.from_user_input(source.crs).to_string(),'bounds':bounds,'preview':preview,
                'nativeResolution':None,'resolutionMissingReason':'Vector features have no raster pixel resolution'}


def inspect_input(path, filename, profile, temporary_directory):
    profile = validate_profile(profile)
    path = Path(path)
    if not path.is_file() or not 0 < path.stat().st_size <= MAX_BYTES:
        reject('Upload must contain 1 byte to 32 MiB.')
    if not isinstance(filename,str) or Path(filename).name != filename or '\\' in filename or len(filename)>160:
        reject('Use a plain filename without paths.')
    suffix = Path(filename).suffix.lower()
    try:
        if suffix == '.csv':
            inspected = inspect_csv(path,profile)
        elif suffix in {'.tif','.tiff'}:
            inspected = inspect_raster(path,profile)
        elif suffix in {'.geojson','.json','.gpkg','.zip'}:
            vector_path = safe_shapefile_archive(path,temporary_directory) if suffix=='.zip' else path
            driver = {'.geojson':'GeoJSON','.json':'GeoJSON','.gpkg':'GPKG','.zip':'ESRI Shapefile'}[suffix]
            inspected = inspect_vector(vector_path,profile,driver)
        else:
            reject('Supported inputs: GeoTIFF/COG, GeoJSON, GPKG, zipped shapefile or CSV.')
    except InputRejected:
        raise
    except Exception:
        # Parser errors can contain internal filesystem paths or untrusted text.
        reject('Input could not be safely decoded with the declared format and mapping.')
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(65536):
            digest.update(chunk)
    return {'inspectorVersion':VERSION,'structuralStatus':'READY','reviewStatus':'PENDING','sha256':digest.hexdigest(),'byteSize':path.stat().st_size,
            'profile':profile,'metadata':inspected,'limitations':['Structural inspection is not scientific validation.','Preview is raw and bounded; mapped scale/offset have not been applied.','No analysis is authorized by upload or metadata inspection.']}
