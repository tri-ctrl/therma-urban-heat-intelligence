"""Public-source acquisition v1. Full provider bytes, bounded transfers, no science results."""
from datetime import datetime, timezone
import hashlib
import json
import os
import ssl
import subprocess
import re
from pathlib import Path
import tempfile
import time
from urllib.parse import urlsplit, urlunsplit

import httpx
from boto3.s3.transfer import TransferConfig
from botocore.exceptions import ClientError
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from rasterio.windows import from_bounds, Window
from shapely.geometry import shape

VERSION = '1.0.0'
STAC = {'LANDSAT': ('https://planetarycomputer.microsoft.com/api/stac/v1', 'landsat-c2-l2'),
        'SENTINEL2': ('https://earth-search.aws.element84.com/v1', 'sentinel-2-l2a')}
HOSTS = {'planetarycomputer.microsoft.com', 'earth-search.aws.element84.com',
         'landsateuwest.blob.core.windows.net', 'landsatlook.usgs.gov',
         'sentinel-cogs.s3.us-west-2.amazonaws.com', 'e84-earth-search-sentinel-data.s3.us-west-2.amazonaws.com',
         'overpass-api.de', 'overpass.kumi.systems', 'overpass.private.coffee', 'download.geofabrik.de',
         'esa-worldcover.s3.eu-central-1.amazonaws.com'}
ASSETS = {'LANDSAT': ['lwir11', 'qa_pixel', 'qa_radsat', 'qa', 'cdist', 'mtl.json'],
          'SENTINEL2': ['red', 'nir', 'swir16', 'scl', 'granule_metadata']}
LICENSES = {
    'LANDSAT': {'license': 'USGS-public-domain', 'licenseUrl': 'https://www.usgs.gov/landsat-missions/landsat-collection-2-level-2-science-products', 'attribution': 'Landsat Collection 2 Level-2 data courtesy of the U.S. Geological Survey'},
    'SENTINEL2': {'license': 'Copernicus-Sentinel-data-legal-notice', 'licenseUrl': 'https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice', 'attribution': 'Contains modified Copernicus Sentinel data; COG conversion by Element 84'}
}
MAX_ASSET_BYTES = 600 * 1024 * 1024
MAX_JOB_BYTES = 3 * 1024 * 1024 * 1024


class AcquisitionInvalid(ValueError):
    pass


class ProviderHTTPError(AcquisitionInvalid):
    def __init__(self,status):
        self.status=status
        super().__init__(f'Provider returned unsupported HTTP status {status}')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def safe_url(url):
    p = urlsplit(url)
    if p.scheme != 'https' or p.hostname not in HOSTS or p.port not in (None, 443) or p.username or p.password or p.fragment:
        raise AcquisitionInvalid('Source URL is outside the public connector allowlist')
    return url


def public_metadata(value):
    if isinstance(value, dict):
        return {k: public_metadata(v) for k, v in value.items()}
    if isinstance(value, list):
        return [public_metadata(v) for v in value]
    if isinstance(value, str) and value.startswith('https://'):
        p = urlsplit(value)
        return urlunsplit((p.scheme, p.netloc, p.path, '', ''))
    return value


def validate_config(config, study):
    allowed = {'startDate', 'endDate', 'maxCloudPercent', 'maxScenes', 'minValidFraction',
               'maxStUncertaintyK', 'minCloudDistanceKm', 'maxPages', 'sentinelMatchDays', 'referenceDatetime'}
    if set(config) - allowed:
        raise AcquisitionInvalid('Unknown acquisition parameter')
    out = dict(startDate='2023-06-01', endDate='2026-09-30', maxCloudPercent=20,
               maxScenes=1, minValidFraction=.7, maxStUncertaintyK=3,
               minCloudDistanceKm=1, maxPages=10, sentinelMatchDays=15)
    out.update(config)
    try:
        start, end = [datetime.strptime(out[k], '%Y-%m-%d').date() for k in ['startDate', 'endDate']]
        if not study['startDate'] <= start.isoformat() <= end.isoformat() <= study['endDate']:
            raise ValueError()
        for key, low, high in [('maxCloudPercent', 0, 100), ('maxScenes', 1, 10), ('minValidFraction', 0, 1),
                               ('maxStUncertaintyK', 0, 100), ('minCloudDistanceKm', 0, 100), ('maxPages', 1, 50), ('sentinelMatchDays', 0, 60)]:
            if isinstance(out[key], bool) or not isinstance(out[key], (int, float)) or not np.isfinite(out[key]) or not low <= out[key] <= high:
                raise ValueError()
        if out.get('referenceDatetime') is not None:
            reference = datetime.fromisoformat(out['referenceDatetime'].replace('Z', '+00:00'))
            if reference.tzinfo is None or not study['startDate'] <= reference.date().isoformat() <= study['endDate']:
                raise ValueError()
        if any(type(out[k]) is not int for k in ['maxScenes', 'maxPages', 'sentinelMatchDays']):
            raise ValueError()
    except (ValueError, TypeError, KeyError):
        raise AcquisitionInvalid('Invalid parameters or dates outside the approved study') from None
    return out


class PublicHTTP:
    def __init__(self, heartbeat, client=None, sleep=time.sleep):
        self.heartbeat = heartbeat
        trust = ssl.create_default_context()
        extra_ca = Path('/run/secrets/build_ca')
        if extra_ca.exists() and extra_ca.stat().st_size:
            trust.load_verify_locations(str(extra_ca))
        self.client = client or httpx.Client(verify=trust, timeout=httpx.Timeout(60, connect=15), follow_redirects=False,
                                             headers={'User-Agent': 'THERMA-acquisition/1.0 (local research POC)', 'Accept-Encoding': 'identity'})
        self.sleep = sleep

    def wait(self, seconds):
        for _ in range(min(int(seconds), 30)):
            self.heartbeat()
            self.sleep(1)

    def fetch(self, url, path, *, method='GET', params=None, data=None, max_bytes=MAX_ASSET_BYTES):
        safe_url(url)
        for attempt in range(3):
            self.heartbeat()
            try:
                digest, size = hashlib.sha256(), 0
                with self.client.stream(method, url, params=params, data=data) as response:
                    if response.status_code in (429, 500, 502, 503, 504):
                        if attempt == 2:
                            raise RuntimeError('Public provider temporarily unavailable')
                        delay = response.headers.get('retry-after', '2')
                        self.wait(min(int(delay) if delay.isdigit() else 2, 30) * (attempt + 1))
                        continue
                    if response.status_code in (401, 403):
                        raise AcquisitionInvalid('Provider denied public access; credentials or source review required')
                    if response.status_code != 200:
                        raise ProviderHTTPError(response.status_code)
                    encoded = response.headers.get('content-encoding', 'identity') != 'identity'
                    declared = None if encoded else response.headers.get('content-length')
                    expected_md5 = None if encoded else response.headers.get('content-md5')
                    etag = response.headers.get('etag')
                    md5 = hashlib.md5(usedforsecurity=False)
                    if declared and int(declared) > max_bytes:
                        raise AcquisitionInvalid('Provider asset exceeds transfer quota')
                    with path.open('wb') as stream:
                        for chunk in response.iter_bytes(65536):
                            self.heartbeat()
                            size += len(chunk)
                            if size > max_bytes:
                                raise AcquisitionInvalid('Provider asset exceeds transfer quota')
                            digest.update(chunk); md5.update(chunk); stream.write(chunk)
                    if not size or declared and size != int(declared):
                        raise httpx.RemoteProtocolError('Incomplete transfer')
                    if expected_md5:
                        import base64
                        if base64.b64encode(md5.digest()).decode() != expected_md5:
                            raise AcquisitionInvalid('Provider Content-MD5 mismatch')
                    # A simple S3 ETag is MD5 for these public unencrypted objects.
                    if urlsplit(url).hostname.endswith('amazonaws.com') and etag and len(etag.strip('"')) == 32 and md5.hexdigest() != etag.strip('"'):
                        raise AcquisitionInvalid('Provider S3 checksum mismatch')
                    return {'sha256': digest.hexdigest(), 'byteSize': size, 'etag': etag,
                            'upstreamChecksum': 'CONTENT_MD5' if expected_md5 else 'S3_ETAG_MD5' if etag and len(etag.strip('"')) == 32 and urlsplit(url).hostname.endswith('amazonaws.com') else 'NOT_PROVIDED',
                            'attempts': attempt + 1, 'lastModified': response.headers.get('last-modified')}
            except (httpx.TransportError, httpx.TimeoutException):
                if attempt == 2:
                    raise RuntimeError('Public transfer exhausted retries') from None
                self.wait(2 ** (attempt + 1))
        raise RuntimeError('Public transfer exhausted retries')

    def json(self, url, directory, **kwargs):
        path = directory / 'response.json'
        self.fetch(url, path, max_bytes=16*1024*1024, **kwargs)
        try:
            return json.loads(path.read_bytes())
        except (ValueError, UnicodeError):
            raise AcquisitionInvalid('Provider returned invalid JSON') from None


def temporal_match(stamp, config):
    reference = config.get('referenceDatetime')
    if reference is None:
        return True
    target = datetime.fromisoformat(reference.replace('Z', '+00:00'))
    return abs((stamp - target).total_seconds()) <= config['sentinelMatchDays'] * 86400


def discover(provider, geometry, config, http, directory):
    base, collection = STAC[provider]
    minx, miny, maxx, maxy = shape(geometry).bounds
    params = {'collections': collection, 'bbox': f'{minx},{miny},{maxx},{maxy}',
              'datetime': config['startDate']+'T00:00:00Z/'+config['endDate']+'T23:59:59Z', 'limit': 100}
    original_query = dict(params)
    url, method, body = base + '/search', 'GET', None
    items, seen, pages = [], set(), []
    complete = False
    for _ in range(config['maxPages']):
        page = http.json(url, directory, method=method, params=params, data=body)
        features = page.get('features', [])
        if not isinstance(features, list) or len(features) > 1000:
            raise AcquisitionInvalid('Invalid STAC page')
        pages.append({'items': len(features), 'sha256': hashlib.sha256(canonical(public_metadata(page)).encode()).hexdigest()})
        for item in features:
            p = item['properties']
            stamp = datetime.fromisoformat(p['datetime'].replace('Z', '+00:00'))
            cloud = p.get('eo:cloud_cover')
            if item['id'] in seen or stamp.month not in [6, 7, 8, 9] or not config['startDate'] <= stamp.date().isoformat() <= config['endDate']:
                continue
            seen.add(item['id'])
            if provider == 'SENTINEL2' and not temporal_match(stamp, config):
                continue
            if not isinstance(cloud, (int, float)) or not 0 <= cloud <= config['maxCloudPercent']:
                continue
            if provider == 'LANDSAT' and (p.get('platform') not in ['landsat-8', 'landsat-9'] or p.get('landsat:correction') != 'L2SP'):
                continue
            if not shape(item['geometry']).intersects(shape(geometry)) or not all(a in item['assets'] for a in ASSETS[provider]):
                continue
            items.append(public_metadata(item))
        links = [link for link in page.get('links', []) if link.get('rel') == 'next']
        if not links:
            complete = True
            break
        link = links[0]
        url = safe_url(link['href'])
        if urlsplit(url).hostname != urlsplit(base).hostname:
            raise AcquisitionInvalid('STAC pagination left its provider')
        method, params, body = link.get('method', 'GET'), None, None
        if method != 'GET':
            raise AcquisitionInvalid('Unsupported STAC pagination method')
    items.sort(key=lambda item: (item['properties']['eo:cloud_cover'], item['properties']['datetime'], item['id']))
    collection_metadata = public_metadata(http.json(base + '/collections/' + collection, directory))
    return items, {'provider': provider, 'collection': collection, 'query': original_query,
                   'pages': pages, 'complete': complete, 'eligibleScenes': len(items),
                   'collectionMetadata': collection_metadata, 'sourceLicense': LICENSES[provider],
                   'temporalMatch': {'status': 'FILTERED' if provider == 'SENTINEL2' and config.get('referenceDatetime') else 'NOT_REQUESTED', 'referenceDatetime': config.get('referenceDatetime'), 'toleranceDays': config['sentinelMatchDays']}}


def landsat_valid(data, qa, saturation, uncertainty, distance, config):
    water = (qa & (1 << 7)) != 0
    valid = (data != 0) & ((qa & 63) == 0) & (saturation == 0) & ~water
    valid &= (uncertainty >= 0) & (uncertainty * .01 <= config['maxStUncertaintyK'])
    valid &= distance * .01 >= config['minCloudDistanceKm']
    return valid, water


def sentinel_valid(scl):
    # Only vegetation / nonvegetated land classes; water and unclassified excluded.
    return np.isin(scl, [4, 5]), scl == 6


def coverage(paths, geometry, provider, config, heartbeat):
    reference = 'lwir11' if provider == 'LANDSAT' else 'scl'
    with rasterio.open(paths[reference]) as src:
        projected = transform_geom('EPSG:4326', src.crs, geometry)
        bounds = shape(projected).bounds
        requested = from_bounds(*bounds, transform=src.transform).round_offsets().round_lengths()
        # Read only small native-resolution windows, never the full-scene raster.
        counts = dict(aoiPixels=0, validLandPixels=0, waterPixels=0, invalidPixels=0)
        import contextlib
        with contextlib.ExitStack() as stack:
            sources = {k: stack.enter_context(rasterio.open(paths[k])) for k in
                       (['lwir11', 'qa_pixel', 'qa_radsat', 'qa', 'cdist'] if provider == 'LANDSAT' else ['scl'])}
            if provider == 'LANDSAT' and any((s.crs, s.transform, s.width, s.height) != (src.crs, src.transform, src.width, src.height) for s in sources.values()):
                raise AcquisitionInvalid('Landsat QA grids are not aligned')
            for row in range(int(requested.row_off), int(requested.row_off + requested.height), 512):
                for col in range(int(requested.col_off), int(requested.col_off + requested.width), 512):
                    heartbeat()
                    w = Window(col, row, min(512, int(requested.col_off+requested.width)-col), min(512, int(requested.row_off+requested.height)-row))
                    inside = geometry_mask([projected], out_shape=(int(w.height), int(w.width)), transform=src.window_transform(w), invert=True)
                    arrays = {k: s.read(1, window=w, boundless=True, fill_value=0) for k, s in sources.items()}
                    if provider == 'LANDSAT':
                        valid, water = landsat_valid(arrays['lwir11'], arrays['qa_pixel'], arrays['qa_radsat'], arrays['qa'], arrays['cdist'], config)
                    else:
                        valid, water = sentinel_valid(arrays['scl'])
                    # Require valid data masks as well as QA (including emissivity gaps).
                    valid &= sources[reference].read_masks(1, window=w, boundless=True) > 0
                    counts['aoiPixels'] += int(inside.sum())
                    counts['validLandPixels'] += int((inside & valid).sum())
                    counts['waterPixels'] += int((inside & water).sum())
                    counts['invalidPixels'] += int((inside & ~valid & ~water).sum())
        fraction = counts['validLandPixels']/counts['aoiPixels'] if counts['aoiPixels'] else None
        return {**counts, 'validFractionOfAoi': fraction, 'minimumValidFraction': config['minValidFraction'],
                'status': 'SUFFICIENT' if fraction is not None and fraction >= config['minValidFraction'] else 'INSUFFICIENT',
                'nullReason': 'NO_AOI_PIXEL_CENTRES' if fraction is None else None,
                'method': 'native-grid-pixel-centres-v1', 'qaGridMeters': abs(src.res[0]),
                'coastalMixedPixels': 'Pixel-centre screening only; mixed shoreline pixels remain uncertain. No subpixel land attribution.',
                'thermalNativeMeters': 100 if provider == 'LANDSAT' else None,
                'analysisGridMeters': 100, 'analysisGridProduced': False}


class Acquirer:
    def __init__(self, storage, bucket, project, heartbeat, http=None):
        self.storage, self.bucket, self.project, self.heartbeat = storage, bucket, project, heartbeat
        self.http = http or PublicHTTP(heartbeat)
        self.total_bytes = 0
        self.progress = 0

    def store(self, path, info):
        key = f"projects/{self.project}/acquired/{info['sha256']}"
        duplicate = False
        try:
            existing = self.storage.head_object(Bucket=self.bucket, Key=key)
            if existing['ContentLength'] != info['byteSize'] or existing.get('Metadata', {}).get('sha256') != info['sha256']:
                raise AcquisitionInvalid('Existing content-addressed object conflicts')
            duplicate = True
        except ClientError as error:
            if error.response['Error']['Code'] not in ['404', 'NoSuchKey', 'NotFound']:
                raise
        if not duplicate:
            self.storage.upload_file(str(path), self.bucket, key, ExtraArgs={'Metadata': {'sha256': info['sha256']}},
                                     Config=TransferConfig(multipart_threshold=8*1024*1024, multipart_chunksize=8*1024*1024, max_concurrency=1),
                                     Callback=lambda count: self.heartbeat())
        # Always read back and hash actual bytes, including reused objects.
        response = self.storage.get_object(Bucket=self.bucket, Key=key)
        digest, count = hashlib.sha256(), 0
        with response['Body'] as stream:
            while chunk := stream.read(1024*1024):
                self.heartbeat(); count += len(chunk); digest.update(chunk)
                if count > info['byteSize']:
                    raise AcquisitionInvalid('Stored object exceeds expected bytes')
        if count != info['byteSize'] or digest.hexdigest() != info['sha256']:
            raise AcquisitionInvalid('Stored object checksum failed')
        self.progress = min(80, self.progress + 5)
        return {**info, 'storageVerified': True, 'duplicate': duplicate}

    def blob(self, path, provider, collection, item, name, metadata=None):
        raw = path.read_bytes() if path.stat().st_size < 16*1024*1024 else None
        if raw is None:
            with path.open('rb') as source:
                digest = hashlib.file_digest(source, 'sha256').hexdigest()
        else:
            digest = hashlib.sha256(raw).hexdigest()
        return dict(provider=provider, collection=collection, itemId=item, asset=name,
                    **self.store(path, {'sha256': digest, 'byteSize': path.stat().st_size}), metadata=metadata or {})

    def native(self, arguments, directory, name, seconds=120):
        output, errors = directory/(name+'.out'), directory/(name+'.errors')
        with output.open('wb') as stdout, errors.open('wb') as stderr:
            process=subprocess.Popen(['prlimit','--as=1610612736','--fsize=67108864','--cpu=120','--',*arguments], stdout=stdout, stderr=stderr,
                                     env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'OMP_NUM_THREADS':'1'})
            deadline=time.monotonic()+seconds
            try:
                while process.poll() is None:
                    self.heartbeat()
                    if time.monotonic()>deadline:
                        raise AcquisitionInvalid('Native OSM extraction exceeded its time quota')
                    try: process.wait(timeout=1)
                    except subprocess.TimeoutExpired: pass
                if process.returncode:
                    raise AcquisitionInvalid(f'Native OSM {name} failed with exit {process.returncode} within resource limits')
            finally:
                if process.poll() is None:
                    process.kill(); process.wait()
        return output, errors

    def geofabrik(self, directory, geometry):
        # Preserve the complete licensed original; extraction is an explicitly derived asset.
        base='https://download.geofabrik.de/asia/gcc-states/'
        extent_url=base+'gcc-states.geojson'
        extent=self.http.json(extent_url,directory)
        region=shape(extent['features'][0]['geometry'] if extent.get('type')=='FeatureCollection' else extent['geometry'] if extent.get('type')=='Feature' else extent)
        if not region.covers(shape(geometry)):
            raise AcquisitionInvalid('Approved AOI is outside the permitted regional extract')
        source=base+'gcc-states-latest.osm.pbf'
        # The provider advertises an HTTP redirect; discover only its dated basename
        # and construct an allowlisted HTTPS URL. Never follow the redirect itself.
        response=self.http.client.head(source,timeout=20)
        if response.status_code in [301,302,307,308]:
            location=urlsplit(response.headers.get('location',''))
            if location.hostname!='download.geofabrik.de' or not re.fullmatch(r'/asia/gcc-states/gcc-states-[0-9]{6}\.osm\.pbf',location.path):
                raise AcquisitionInvalid('Unexpected regional source discovery redirect')
            source='https://download.geofabrik.de'+location.path
        elif response.status_code!=200:
            raise RuntimeError('Regional source discovery unavailable')
        raw=directory/'regional-original.osm.pbf'
        md5_path=directory/'upstream.md5'
        self.http.fetch(source+'.md5',md5_path,max_bytes=1024)
        expected=md5_path.read_text().split()[0]
        if not re.fullmatch('[0-9a-f]{32}',expected):
            raise AcquisitionInvalid('Invalid provider checksum document')
        cache_id=hashlib.sha256((source+'|'+expected).encode()).hexdigest()
        cache_key=f'projects/{self.project}/acquisition-cache/{cache_id}.json'
        try:
            cached=self.storage.get_object(Bucket=self.bucket,Key=cache_key)
            with cached['Body'] as body:
                cached_bytes=body.read(4097)
            if len(cached_bytes)>4096:
                raise AcquisitionInvalid('Source cache metadata exceeds limit')
            info=json.loads(cached_bytes)
            if not re.fullmatch('[0-9a-f]{64}',info['sha256']) or not 0<info['byteSize']<=MAX_ASSET_BYTES:
                raise AcquisitionInvalid('Invalid source cache metadata')
            obj=self.storage.get_object(Bucket=self.bucket,Key=f"projects/{self.project}/acquired/{info['sha256']}")
            digest,count=hashlib.sha256(),0
            with obj['Body'] as body, raw.open('wb') as target:
                while chunk:=body.read(1024*1024):
                    self.heartbeat();count+=len(chunk);digest.update(chunk);target.write(chunk)
                    if count>info['byteSize']:
                        raise AcquisitionInvalid('Cached source exceeds expected bytes')
            if count!=info['byteSize'] or digest.hexdigest()!=info['sha256']:
                raise AcquisitionInvalid('Cached source checksum mismatch')
        except ClientError as error:
            if error.response['Error']['Code'] not in ['404','NoSuchKey','NotFound']:
                raise
            info=self.http.fetch(source,raw)
        with raw.open('rb') as stream:
            if hashlib.file_digest(stream,lambda:hashlib.md5(usedforsecurity=False)).hexdigest()!=expected:
                raise AcquisitionInvalid('Geofabrik provider MD5 mismatch')
        stored_original = self.store(raw,info)
        self.storage.put_object(Bucket=self.bucket,Key=cache_key,Body=canonical(info).encode(),ContentType='application/json')
        header_path,_=self.native(['osmium','fileinfo','-j',str(raw)],directory,'header')
        header=json.loads(header_path.read_bytes())
        options=header.get('header',{}).get('option',{})
        stamp=options.get('osmosis_replication_timestamp') or info['lastModified']
        if not stamp:
            raise AcquisitionInvalid('Regional OSM source lacks a snapshot timestamp')
        west,south,east,north=shape(geometry).bounds
        clip=directory/'context.osm.pbf'
        self.native(['osmconvert',str(raw),f'-b={west},{south},{east},{north}','--complete-ways','--hash-memory=256','--out-pbf',f'-t={directory}/convert-temp',f'-o={clip}'],directory,'extract')
        context=directory/'context.geojson'
        _,errors=self.native(['osmium','export','--show-errors','--attributes=type,id,version,timestamp','--add-unique-id=type_id','--overwrite','-o',str(context),str(clip)],directory,'export')
        if context.stat().st_size>16*1024*1024:
            raise AcquisitionInvalid('Derived OSM context exceeds its 16 MiB limit')
        features=json.loads(context.read_bytes())['features']
        if not features:
            raise AcquisitionInvalid('Regional extract contains no AOI context features')
        # Geometry failures are retained, never silently represented as complete coverage.
        error_bytes=errors.stat().st_size
        metadata={'sourceEndpoint':source,'extentSource':extent_url,'timestamp':stamp,'license':'ODbL-1.0',
                  'attribution':'© OpenStreetMap contributors; regional extract by Geofabrik',
                  'licenseUrl':'https://www.openstreetmap.org/copyright','upstreamMd5':expected,
                  'historicalAlignment':False,'completeness':'UNKNOWN','featureCount':len(features),
                  'selection':'Approved AOI bounding box, complete ways; geometry may extend beyond AOI',
                  'extractor':'osmconvert-complete-ways-hash256-v1','exporter':'osmium-export-v1','exportErrorBytes':error_bytes,'header':header,'originalSha256':info['sha256']}
        assets=[dict(provider='OSM',collection='geofabrik-gcc-states',itemId=stamp,asset='original.osm.pbf',
                     **stored_original,metadata={**metadata,'extent':'GCC regional source, before extraction','upstreamChecksum':'MD5_VERIFIED'})]
        for path,name in [(clip,'context.osm.pbf'),(context,'context.geojson'),(md5_path,'provider.md5'),(errors,'export-errors.txt')]:
            if path.stat().st_size:
                assets.append(self.blob(path,'OSM','geofabrik-gcc-states',stamp,name,metadata))
        report={'provider':'OSM','adapter':'geofabrik-regional-fallback-v1','dateFiltering':'NOT_APPLICABLE_SOURCE_SNAPSHOT',
                'metadata':metadata,'source':source,'sourceExtentVerified':True}
        return assets,[{'status':'SNAPSHOT','elements':len(features),'completeness':'UNKNOWN','historicalAlignment':False,'exportErrorBytes':error_bytes}],report

    def run(self, snapshot):
        config = validate_config(snapshot['config'], snapshot['study'])
        geometry, provider = snapshot['geometry'], snapshot['provider']
        results, assets = [], []
        with tempfile.TemporaryDirectory(prefix='therma-acquisition-') as temporary:
            directory = Path(temporary)
            if provider == 'OSM':
                # Current snapshot only: never pretend OSM features are historical 2023 observations.
                west, south, east, north = shape(geometry).bounds
                bbox = f'{south},{west},{north},{east}'
                selectors = ''.join(f'nwr["{tag}"]({bbox});' for tag in ['building','highway','leisure','landuse','amenity','natural','public_transport'])
                query = f'[out:json][timeout:30][maxsize:16777216];({selectors});out geom;'
                endpoint = 'https://overpass.private.coffee/api/interpreter'
                try:
                    raw_path = directory/'osm.json'
                    info = self.http.fetch(endpoint, raw_path, params={'data': query}, max_bytes=16*1024*1024)
                    try:
                        document = json.loads(raw_path.read_bytes())
                    except (ValueError, UnicodeError):
                        raise RuntimeError('OSM provider returned a non-data response') from None
                    if document.get('remark') or not isinstance(document.get('elements'), list) or not document.get('osm3s', {}).get('timestamp_osm_base'):
                        raise RuntimeError('OSM response is partial or lacks snapshot provenance')
                    assets.append(self.blob(raw_path, provider, 'overpass-current', document['osm3s']['timestamp_osm_base'], 'osm.json',
                                            {'query': query, 'sourceEndpoint': endpoint, 'license': 'ODbL-1.0', 'attribution': '© OpenStreetMap contributors',
                                             'licenseUrl': 'https://www.openstreetmap.org/copyright', 'timestamp': document['osm3s']['timestamp_osm_base'],
                                             'featureCount': len(document['elements']), 'extent': 'AOI bounding box; includes outside-AOI context',
                                             'historicalAlignment': False, 'completeness': 'UNKNOWN'}))
                    results.append({'status': 'SNAPSHOT', 'elements': len(document['elements']), 'completeness': 'UNKNOWN', 'historicalAlignment': False})
                    report = {'provider': provider, 'dateFiltering': 'NOT_APPLICABLE_CURRENT_OSM_SNAPSHOT'}
                except (RuntimeError, AcquisitionInvalid, ValueError):
                    assets, results, report = self.geofabrik(directory, geometry)
                    report['failedProvider'] = {'endpoint': endpoint, 'status': 'UNAVAILABLE_OR_PARTIAL', 'query': query}
            else:
                items, report = discover(provider, geometry, config, self.http, directory)
                # Discovery is persisted even when no observation passes quality checks.
                attempted = []
                for item in items:
                    if len(results) >= config['maxScenes'] or len(attempted) >= 10:
                        break
                    item_id, paths = item['id'], {}
                    collection = item['collection']
                    item_path = directory/'item.json'; item_path.write_text(canonical(item))
                    assets.append(self.blob(item_path, provider, collection, item_id, 'stac-item.json', {'dataMode': 'REAL'}))
                    for name in ASSETS[provider]:
                        self.heartbeat()
                        fallback=None
                        def fetch_asset(selected):
                            candidate=item['assets'][selected];source=safe_url(candidate['href']);target=directory/selected
                            if provider=='LANDSAT':
                                signed=self.http.json('https://planetarycomputer.microsoft.com/api/sas/v1/sign',directory,params={'href':source})
                                download=signed['href']
                            else:download=source
                            return candidate,source,target,self.http.fetch(download,target)
                        try:
                            asset,href,path,info=fetch_asset(name)
                        except ProviderHTTPError as error:
                            if provider!='LANDSAT' or name!='mtl.json' or error.status!=404 or 'mtl.xml' not in item['assets']:
                                raise AcquisitionInvalid(f'{provider} asset {name}: {error}') from None
                            # Preserve the advertised native XML, never manufacture a JSON original.
                            fallback={'advertisedAsset':'mtl.json','httpStatus':404,'selectedNativeAsset':'mtl.xml'}
                            name='mtl.xml'
                            try:asset,href,path,info=fetch_asset(name)
                            except AcquisitionInvalid as xml_error:raise AcquisitionInvalid(f'LANDSAT asset mtl.xml: {xml_error}') from None
                        except AcquisitionInvalid as error:
                            # Source names and HTTP codes are safe diagnostics; never include signed URLs.
                            raise AcquisitionInvalid(f'{provider} asset {name}: {error}') from None
                        self.total_bytes += info['byteSize']
                        if self.total_bytes > MAX_JOB_BYTES:
                            raise AcquisitionInvalid('Acquisition job exceeds its 3 GiB transfer quota')
                        expected = asset.get('file:checksum') or asset.get('checksum:multihash')
                        if expected and expected.startswith('1220') and info['sha256'] != expected[4:]:
                            raise AcquisitionInvalid('STAC SHA-256 mismatch')
                        stored = self.store(path, info)
                        metadata = {'source': href, 'stacAsset': asset, 'acquiredAt': item['properties']['datetime'],
                                    'platform': item['properties']['platform'], 'measurement': 'LAND_SURFACE_TEMPERATURE' if provider == 'LANDSAT' and name == 'lwir11' else 'QUALITY' if name in ['qa_pixel','qa_radsat','qa','cdist','scl'] else 'OPTICAL_OR_METADATA',
                                    **LICENSES[provider], 'catalogLicense': report['collectionMetadata'].get('license'), 'providerChecksumProvided': bool(expected),
                                    'evidenceClass': 'OBSERVED', 'reviewStatus': 'PENDING'}
                        if fallback:metadata['nativeMetadataFallback']=fallback
                        if name in ['mtl.json','mtl.xml']:
                            metadata.update(assetRole='ORIGINAL_PRODUCT_METADATA',nativeMetadataFormat='USGS_MTL_XML' if name=='mtl.xml' else 'USGS_MTL_JSON')
                        if path.suffix.lower() not in ['.json', '.xml'] and name != 'granule_metadata':
                            with rasterio.open(path) as src:
                                metadata['raster'] = {'crs': str(src.crs), 'transform': list(src.transform), 'shape': [src.height,src.width], 'resolution': list(src.res), 'nodata': src.nodata, 'dtype': src.dtypes[0], 'scales': list(src.scales), 'offsets': list(src.offsets)}
                        assets.append(dict(provider=provider, collection=collection, itemId=item_id, asset=name, **stored, metadata=metadata))
                        paths[name] = path
                    qa = coverage(paths, geometry, provider, config, self.heartbeat)
                    result = {'itemId': item_id, 'datetime': item['properties']['datetime'], 'coverage': qa}
                    attempted.append(result)
                    if qa['status'] == 'SUFFICIENT':
                        results.append(result)
                    for local in paths.values():
                        local.unlink()
                report['attemptedScenes'] = attempted
                report['selectedScenes'] = len(results)
            report_path = directory/'discovery.json'; report_path.write_text(canonical(report))
            assets.append(self.blob(report_path, provider, 'acquisition-discovery-v1', snapshot['approvalId'], 'discovery.json'))
        return {'schemaVersion': 1, 'adapterVersion': VERSION, 'dataMode': 'REAL', 'evidenceClass': 'OBSERVED',
                'reviewStatus': 'PENDING', 'provider': provider, 'config': config, 'assets': assets, 'observations': results,
                'status': 'READY' if results else 'NO_VALID_OBSERVATIONS',
                'completedAt': datetime.now(timezone.utc).isoformat(),
                'limitations': ['Acquisition and native QA screening only; no air temperature, UTCI, causal effect, cooling or scientific validation.',
                                'Native pixel-centre coverage is approximate; coastal mixed pixels remain uncertain.',
                                'No persistence result: at least five comparable valid scenes and an approved matched reference are required.',
                                'Temporal filtering is eligibility only; cross-sensor paired scientific inference remains disabled.']}
