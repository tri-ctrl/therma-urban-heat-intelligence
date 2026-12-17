"""Retained WorldPop adapter and independent reproduction; no network acquisition."""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import tempfile
import numpy as np
import rasterio
from rasterio.features import geometry_window
from shapely.geometry import box, mapping, shape
from shapely.ops import transform
from pyproj import Transformer
from acquisition import Acquirer
from population_cog import prepare_population_cog
from tile_verification import read_verified

VERSION = '1.1.0'
PRODUCT = json.loads(Path(__file__).with_name('population-source-v1.json').read_text())
PROJECT = Transformer.from_crs(4326, 6933, always_xy=True).transform
LIMIT = 2500


def inspect_native(path, geometry, heartbeat=lambda: None):
    """Scan original blockwise, then retain complete native footprints in a bounded window."""
    aoi = shape(geometry)
    if not aoi.is_valid or aoi.is_empty or aoi.geom_type not in ('Polygon', 'MultiPolygon'):
        raise ValueError('Valid approved population AOI required')
    with rasterio.open(path) as src:
        if (src.count, str(src.crs), src.width, src.height, src.dtypes[0], src.nodata) != (1, 'EPSG:4326', 6324, 4298, 'float32', -99999):
            raise ValueError('Exact retained WorldPop product grid required')
        if not all(math.isclose(v, 1 / 1200, abs_tol=1e-11) for v in src.res) or src.transform.b != 0 or src.transform.d != 0:
            raise ValueError('Exact native 3 arc-second affine support required')
        if not aoi.intersects(box(*src.bounds)):
            raise ValueError('AOI does not intersect source')
        for _, window in src.block_windows(1):
            heartbeat()
            valid = src.read(1, window=window, masked=True).compressed()
            if not np.isfinite(valid).all() or (valid < 0).any():
                raise ValueError('Population values must be finite nonnegative counts')
        window = geometry_window(src, [geometry])
        if window.width * window.height > LIMIT:
            raise ValueError('Native population window exceeds 2500 cells; no truncation permitted')
        values = src.read(1, window=window, masked=True)
        profile = src.profile.copy()
        profile.update(width=int(window.width), height=int(window.height), transform=src.window_transform(window))
        return values, profile, int(window.row_off), int(window.col_off)


def native_cells(values, affine, row_offset=0, col_offset=0):
    cells = []
    for r in range(values.shape[0]):
        for c in range(values.shape[1]):
            # Shared corners transform identically; edges are straight chords in the equal-area CRS.
            west, north = affine * (c, r)
            east, south = affine * (c + 1, r + 1)
            polygon = transform(PROJECT, box(west, south, east, north))
            count = None if np.ma.is_masked(values[r, c]) else float(values[r, c])
            cells.append({'id': f'R{r+row_offset}C{c+col_offset}', 'geometry': mapping(polygon),
                          'count': count, 'nullReason': 'SOURCE_NODATA' if count is None else None})
    return cells


def write_derivatives(path, geometry, directory, heartbeat=lambda: None):
    values, profile, row, col = inspect_native(path, geometry, heartbeat)
    cells = native_cells(values, profile['transform'], row, col)
    aoi = transform(PROJECT, shape(geometry))
    valid_area = math.fsum(shape(c['geometry']).intersection(aoi).area for c in cells if c['count'] is not None)
    supported = math.fsum(shape(c['geometry']).intersection(aoi).area for c in cells)
    # Keep full boundary-cell counts but exclude cells entirely outside the authorized AOI.
    outside = np.array([shape(c['geometry']).intersection(aoi).area <= 0 for c in cells]).reshape(values.shape)
    values = np.ma.array(values, mask=np.ma.getmaskarray(values) | outside)
    # Density is derived per full native footprint, never a resampled population count.
    density = np.array([(-99999 if c['count'] is None else c['count'] / shape(c['geometry']).area * 1e6) for c in cells], dtype='float32').reshape(values.shape)
    density[outside] = -99999
    outputs = []
    for name, data, semantic in [('population-count', values.filled(-99999), 'population_count'), ('population-density', density, 'population_density')]:
        original = Path(directory) / (name + '.tif')
        out = Path(directory) / (name + '-cog.tif')
        with rasterio.open(original, 'w', **profile) as dst:
            dst.write(data.astype('float32'), 1)
            dst.update_tags(productId=PRODUCT['productId'], sourceSha256=PRODUCT['sha256'], referenceYear='2020',
                            units='estimated persons per native cell' if semantic == 'population_count' else 'estimated persons per km2 of native cell',
                            modification='THERMA native-window extraction; density derived using EPSG:6933 equal-area footprint area',
                            redistribution='DISABLED_PENDING_LICENCE_APPLICABILITY')
        check = prepare_population_cog(original, out, semantic, heartbeat)
        outputs.append((out, check))
    return outputs, {'sourceCellCount': len(cells), 'nativeWindow': {'rowOffset': row, 'colOffset': col, 'width': values.shape[1], 'height': values.shape[0]},
                     'aoiAreaM2': aoi.area, 'supportedAreaM2': supported, 'validAreaM2': valid_area,
                     'noDataAreaM2': supported - valid_area, 'validCoverageFraction': valid_area / aoi.area,
                     'displayScope': 'Native cells intersecting authorized AOI only; full boundary-cell counts retained, wholly outside cells masked',
                     'nativeResolution': PRODUCT['nativeResolution'], 'analysisResolution': 'Full native cells; area-weighted EPSG:6933 equal-area intersections',
                     'sourceProduct': PRODUCT}


class PopulationRunner:
    def __init__(self, storage, bucket, project, heartbeat):
        self.storage, self.bucket, self.project, self.heartbeat = storage, bucket, project, heartbeat
        self.progress = 0

    def run(self, snapshot):
        if snapshot.get('product') != PRODUCT or snapshot.get('dataMode') != 'REAL':
            raise ValueError('Exact authorized REAL population source required')
        source = PRODUCT
        writer = Acquirer(self.storage, self.bucket, self.project, self.heartbeat)
        with tempfile.TemporaryDirectory(prefix='therma-population-') as directory:
            path = Path(directory) / 'are_ppp_2020.tif'
            path.write_bytes(read_verified(self.storage, self.bucket, self.project, source, 60000000))
            self.progress = 20
            outputs, summary = write_derivatives(path, snapshot['geometry'], directory, self.heartbeat)
            assets = [writer.blob(path, 'POPULATION', 'worldpop-6514-v1', PRODUCT['productId'], path.name, PRODUCT)]
            for out, check in outputs:
                self.heartbeat()
                assets.append(writer.blob(out, 'POPULATION', 'worldpop-6514-v1', snapshot['runId'], out.name,
                                          {**PRODUCT, 'assetRole': 'LOCAL_RESEARCH_DISPLAY', 'cog': check, 'modified': True}))
        self.progress = 80
        return {'schemaVersion': 1, 'provider': 'POPULATION', 'dataMode': 'REAL', 'evidenceClass': 'MODELLED',
                'reviewStatus': 'PENDING', 'status': 'READY', 'summary': summary, 'assets': assets,
                'completedAt': datetime.now(timezone.utc).isoformat(),
                'limitations': ['Modelled residential population2020; no actual occupancy, personal exposure or health risk.',
                                'Missing coverage is unknown; no extrapolation. Independent validation NOT_PERFORMED.',
                                PRODUCT['restrictionReason']]}


def verify_population(storage, bucket, project, manifest):
    """Reproduce every derived pixel from the preserved original before atomic publication."""
    if manifest.get('product') != PRODUCT or manifest.get('dataMode') != 'REAL':
        raise ValueError('Population product/REAL isolation mismatch')
    assets = {a['asset']: a for a in manifest['result']['assets']}
    if set(assets) != {'are_ppp_2020.tif', 'population-count-cog.tif', 'population-density-cog.tif'}:
        raise ValueError('Exact population publication assets required')
    original = assets['are_ppp_2020.tif']
    if original['sha256'] != PRODUCT['sha256'] or original['byteSize'] != PRODUCT['byteSize']:
        raise ValueError('Population original receipt differs')
    with tempfile.TemporaryDirectory(prefix='therma-verify-population-') as directory:
        path = Path(directory) / 'are_ppp_2020.tif'
        path.write_bytes(read_verified(storage, bucket, project, original, 60000000))
        outputs, summary = write_derivatives(path, manifest['geometry'], directory)
        if summary != manifest['result']['summary']:
            raise ValueError('Population coverage/provenance reproduction differs')
        for expected, _ in outputs:
            actual = Path(directory) / ('actual-' + expected.name)
            actual.write_bytes(read_verified(storage, bucket, project, assets[expected.name], 4 * 1024 * 1024))
            if hashlib.sha256(actual.read_bytes()).digest() != hashlib.sha256(expected.read_bytes()).digest():
                raise ValueError('Population derivative reproduction differs')
