"""Reproduce the unapproved Al Reem proposal from an archived OSM response.

Uses local PostGIS for technical validation and metric projection. No network
request, geometry repair, simplification, active AOI creation or approval occurs.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET

ALGORITHM = 'osm-closed-outer-ways-v1'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def persist(output):
    feature = json.loads((output / 'proposal.geojson').read_text())
    p = feature['properties']
    if p['approval_status'] != 'PENDING' or p['acquisition_authorized']:
        raise ValueError('Only unapproved proposals may be persisted')
    geometry = canonical(feature['geometry'])
    if hashlib.sha256(geometry.encode()).hexdigest() != p['geometry_sha256']:
        raise ValueError('Proposal geometry hash does not match')
    def literal(value):
        return "'" + value.replace("'", "''") + "'"
    values = [literal(p['proposal_key']), str(int(p['version'])), literal(p['name']),
              'ST_SetSRID(ST_GeomFromGeoJSON(' + literal(geometry) + '),4326)',
              literal(p['geometry_sha256']), literal(canonical(p['source'])) + '::jsonb',
              literal(canonical(p['technical_validation'])) + '::jsonb']
    sql = ('INSERT INTO therma.aoi_proposal (proposal_key,version,name,geom,geometry_sha256,source,technical_validation) VALUES ('
           + ','.join(values) + ') ON CONFLICT (proposal_key,version) DO NOTHING;\n'
           + 'SELECT geometry_sha256,review_status,source->>\'source_sha256\' FROM therma.aoi_proposal WHERE proposal_key='
           + literal(p['proposal_key']) + ' AND version=' + str(int(p['version'])) + ';')
    result = subprocess.check_output(['docker', 'compose', 'exec', '-T', 'postgres', 'psql', '-X',
        '-U', 'therma_app', '-d', 'therma', '-v', 'ON_ERROR_STOP=1', '-tA'], input=sql, text=True)
    expected = p['geometry_sha256'] + '|PENDING|' + p['source']['source_sha256']
    if expected not in result.splitlines():
        raise ValueError('Existing proposal version differs; preserve it and create a new version')
    print('Database proposal version and source/geometry hashes verified; review remains PENDING')


def prepare(source, output):
    raw = source.read_bytes()
    if len(raw) > 4 * 1024 * 1024:
        raise ValueError('Source exceeds the bounded 4 MiB proposal limit')
    root = ET.fromstring(raw)
    relations = root.findall('relation')
    if len(relations) != 1 or relations[0].get('id') != '4249069':
        raise ValueError('Expected exactly OSM relation 4249069')
    relation = relations[0]
    tags = {t.get('k'): t.get('v') for t in relation.findall('tag')}
    if tags.get('type') != 'multipolygon' or tags.get('place') != 'island':
        raise ValueError('Source is not the identified island multipolygon')
    nodes = {n.get('id'): [float(n.get('lon')), float(n.get('lat'))] for n in root.findall('node')}
    ways = {w.get('id'): w for w in root.findall('way')}
    coordinates, members = [], []
    for member in relation.findall('member'):
        if member.get('type') != 'way' or member.get('role') != 'outer':
            raise ValueError('This versioned converter supports closed outer ways only')
        way = ways[member.get('ref')]
        refs = [n.get('ref') for n in way.findall('nd')]
        if len(refs) < 4 or refs[0] != refs[-1]:
            raise ValueError('Source way is not closed; no automatic repair permitted')
        ring = [nodes[ref] for ref in refs]
        if not all(54.35 < lon < 54.45 and 24.45 < lat < 24.55 for lon, lat in ring):
            raise ValueError('Coordinate order or geographic extent is outside Al Reem vicinity')
        coordinates.append([ring])
        members.append({'way_id': way.get('id'), 'version': int(way.get('version')),
                        'timestamp': way.get('timestamp'), 'coordinates': len(ring)})
    geometry = {'type': 'MultiPolygon', 'coordinates': coordinates}
    encoded = canonical(geometry)
    sql = """
    WITH q AS (SELECT public.ST_SetSRID(public.ST_GeomFromGeoJSON('%s'),4326) g)
    SELECT json_build_object(
      'valid', ST_IsValid(g), 'valid_reason', ST_IsValidReason(g),
      'srid', ST_SRID(g), 'geometry_type', ST_GeometryType(g),
      'empty', ST_IsEmpty(g), 'coordinate_count', ST_NPoints(g),
      'component_count', ST_NumGeometries(g),
      'bbox', json_build_array(ST_XMin(g),ST_YMin(g),ST_XMax(g),ST_YMax(g)),
      'centroid', ST_AsGeoJSON(ST_Centroid(g))::json,
      'geodesic_area_m2', ST_Area(g::geography),
      'utm40n_area_m2', ST_Area(ST_Transform(g,32640)),
      'components_m2', (SELECT json_agg(ST_Area(d.geom::geography)) FROM ST_Dump(g) d),
      'projected_geometry', ST_AsGeoJSON(ST_Transform(g,32640),6)::json,
      'postgis_version', PostGIS_Full_Version()) FROM q
    """ % encoded
    result = subprocess.check_output(['docker', 'compose', 'exec', '-T', 'postgres',
        'psql', '-X', '-U', 'therma', '-d', 'therma', '-tAc', sql], text=True)
    validation = json.loads(result)
    projected = validation.pop('projected_geometry')
    if not validation['valid'] or validation['empty'] or validation['srid'] != 4326:
        raise ValueError('PostGIS rejected source geometry; scientific review required')
    validation.update(coordinate_order='longitude,latitude', algorithm=ALGORITHM,
                      geometry_repair_applied=False, simplification_applied=False,
                      scientific_validation='NOT_PERFORMED', validation_review_status='PENDING')
    source_info = {
        'provider': 'OpenStreetMap contributors', 'osm_type': 'relation', 'osm_id': 4249069,
        'relation_version': int(relation.get('version')), 'relation_timestamp': relation.get('timestamp'),
        'members': members, 'tags': tags,
        'source_url': 'https://www.openstreetmap.org/relation/4249069',
        'download_url': 'https://api.openstreetmap.org/api/0.6/relation/4249069/full',
        'retrieved_at': datetime.fromtimestamp(source.stat().st_mtime, timezone.utc).isoformat(timespec='seconds'),
        'source_sha256': hashlib.sha256(raw).hexdigest(),
        'license': 'ODbL-1.0', 'license_url': 'https://opendatacommons.org/licenses/odbl/1-0/',
        'attribution': '\u00a9 OpenStreetMap contributors',
        'attribution_url': 'https://www.openstreetmap.org/copyright',
        'source_role': 'Crowdsourced island coastline; not an official administrative or cadastral boundary',
    }
    properties = {
        'proposal_key': 'al-reem-island-osm-4249069', 'version': 1,
        'name': 'Al Reem Island coastline group, Abu Dhabi, UAE',
        'intended_data_mode': 'REAL', 'approval_status': 'PENDING',
        'acquisition_authorized': False, 'source': source_info,
        'geometry_sha256': hashlib.sha256(encoded.encode()).hexdigest(),
        'technical_validation': validation,
    }
    output.mkdir(parents=True, exist_ok=True)
    destination = output / 'source.osm'
    if source.resolve() != destination.resolve():
        shutil.copy2(source, destination)
    (output / 'proposal.geojson').write_text(json.dumps({'type': 'Feature', 'properties': properties,
                                                       'geometry': geometry}, indent=2, ensure_ascii=True) + '\n')
    (output / 'validation.json').write_text(json.dumps(validation, indent=2) + '\n')
    with (output / 'boundary-coordinates.csv').open('w') as stream:
        writer = csv.writer(stream)
        writer.writerow(['component', 'ring', 'vertex', 'longitude', 'latitude'])
        for component, polygon in enumerate(coordinates, 1):
            for ring_id, ring in enumerate(polygon):
                for vertex, point in enumerate(ring):
                    writer.writerow([component, ring_id, vertex, *point])
    preview(output, projected, properties)
    print(json.dumps({k: validation[k] for k in ('valid', 'coordinate_count', 'component_count', 'bbox',
                                               'geodesic_area_m2', 'utm40n_area_m2', 'components_m2')}, indent=2))
    print('Proposal persisted to', output, '; approval remains PENDING')


def preview(output, projected, properties):
    points = [p for poly in projected['coordinates'] for ring in poly for p in ring]
    xmin, xmax = min(p[0] for p in points), max(p[0] for p in points)
    ymin, ymax = min(p[1] for p in points), max(p[1] for p in points)
    scale = min(720 / (xmax - xmin), 620 / (ymax - ymin))
    ox = 110 + (720 - (xmax - xmin) * scale) / 2
    def xy(p):
        return ox + (p[0] - xmin) * scale, 770 - (p[1] - ymin) * scale
    paths = []
    colors = ['#245a46', '#9d5729', '#5b5394']
    for i, polygon in enumerate(projected['coordinates']):
        parts = []
        for ring in polygon:
            parts.append('M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in map(xy, ring)) + ' Z')
        paths.append(f'<path d="{" ".join(parts)}" fill="{colors[i % 3]}" fill-opacity=".22" stroke="{colors[i % 3]}" stroke-width="2"/>')
        # Label inside component bounding extent; exact geometry is unchanged.
        ring = polygon[0]
        cx = (min(p[0] for p in ring) + max(p[0] for p in ring)) / 2
        cy = (min(p[1] for p in ring) + max(p[1] for p in ring)) / 2
        x, y = xy([cx, cy])
        paths.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-size="22" font-weight="700">{i+1}</text>')
    grid = []
    for value in range(int(xmin // 1000) * 1000, int(xmax) + 1001, 1000):
        x, _ = xy([value, ymin])
        if 65 < x < 865:
            grid.append(f'<path d="M{x:.1f},145 V795" stroke="#cfdbdd"/><text x="{x:.1f}" y="817" text-anchor="middle" font-size="12">{value}</text>')
    for value in range(int(ymin // 1000) * 1000, int(ymax) + 1001, 1000):
        _, y = xy([xmin, value])
        if 145 < y < 795:
            grid.append(f'<path d="M65,{y:.1f} H865" stroke="#cfdbdd"/><text x="61" y="{y+4:.1f}" text-anchor="end" font-size="11">{value}</text>')
    area = properties['technical_validation']['geodesic_area_m2'] / 1e6
    length = scale * 1000
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="1040" viewBox="0 0 960 1040" role="img" aria-labelledby="title desc">
<title id="title">Proposed Al Reem Island study AOI: scientific approval pending</title>
<desc id="desc">Three original OSM coastline components, north up, projected in UTM zone 40N. Not an official administrative boundary. Geodesic area {area:.3f} square kilometres.</desc>
<rect width="960" height="1040" fill="#f5f7f3"/>
<g font-family="Arial,sans-serif" fill="#243b32">
<text x="44" y="42" font-size="27" font-weight="700">Al Reem Island | Proposed study AOI</text>
<text x="44" y="72" font-size="17">Abu Dhabi, United Arab Emirates · real geographic source</text>
<rect x="44" y="89" width="872" height="34" rx="5" fill="#fae4ca"/>
<text x="57" y="112" font-size="17" font-weight="700">PENDING SCIENTIFIC APPROVAL · Acquisition is not authorized</text>
<rect x="65" y="145" width="800" height="650" fill="#e5eff2" stroke="#9aaeb0"/>
{''.join(grid)}{''.join(paths)}
<path d="M892,210 V159 M884,172 L892,158 L900,172" fill="none" stroke="#243b32" stroke-width="3"/>
<text x="892" y="148" text-anchor="middle" font-size="16">N</text>
<text x="465" y="842" text-anchor="middle" font-size="14">Easting (m) · northing (m) · WGS84 / UTM 40N (EPSG:32640)</text>
<path d="M90,867 h{length:.2f} m-{length:.2f},-5 v10 m{length:.2f},-10 v10" fill="none" stroke="#243b32" stroke-width="3"/>
<text x="90" y="891" font-size="14">1 km</text>
<text x="350" y="879" font-size="19" font-weight="700">Geodesic area: {area:.3f} km² · 3 components</text>
<text x="44" y="923" font-size="15">Original coordinates: WGS84 EPSG:4326, longitude then latitude. No repair or simplification.</text>
<text x="44" y="948" font-size="15">Mapped coastline group; includes detached pieces. Offshore context is not mapped here.</text>
<text x="44" y="973" font-size="15">© OpenStreetMap contributors · ODbL 1.0 · Relation 4249069 v15</text>
<text x="44" y="998" font-size="14">https://www.openstreetmap.org/copyright · Not a cadastral or official administrative boundary</text>
</g></svg>'''
    (output / 'map-preview.svg').write_text(svg)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--persist', action='store_true', help='Stage proposal in therma.aoi_proposal, with PENDING review only')
    args = parser.parse_args()
    prepare(args.source, args.output)
    if args.persist:
        persist(args.output)
