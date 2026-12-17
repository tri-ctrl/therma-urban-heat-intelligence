"""Read-only TH-014 acceptance against retained inputs; no processing or ingestion."""
import json
import os
import unittest
import uuid
import httpx
from shapely.geometry import shape
from shapely.ops import unary_union
from check_workspace import API, token
from check_database import connect
from check_hotspots import schema


def geometry_parts(geometry, names):
    if geometry.geom_type in names:
        return [geometry]
    return [part for child in getattr(geometry, 'geoms', []) for part in geometry_parts(child, names)]

PROJECT='1bdc93b0-c696-5843-8a44-a30d7af9987b'
AOI='6862c7ae-8381-586d-9c82-f9b828eeca1c'
HOTSPOT='25484fa7-e582-47c3-bcff-4f534fb9ff50'
CATALOGUE='02a65d64-32ea-4350-bafc-fec62d6e195f'

class ContextPrivacy(unittest.TestCase):
    def test_anonymous_denied(self):
        self.assertEqual(httpx.get(API+'/spatial-context').status_code,401)

    def test_metric_geometry_fixture_intersection_union_and_buffer(self):
        # Explicit synthetic metric fixture; read-only VALUES, no database records.
        with connect() as db:
            area,length,buffer_area=db.execute("""
              WITH g AS (SELECT ST_MakeEnvelope(0,0,100,100,32640) a,
                                ST_MakeEnvelope(50,0,150,100,32640) b)
              SELECT ST_Area(ST_Intersection(a,b)),
                     ST_Length(ST_Intersection(ST_GeomFromText('LINESTRING(-50 50,200 50)',32640),a)),
                     ST_Area(ST_Buffer(a,100)) FROM g
            """).fetchone()
        self.assertAlmostEqual(area,5000);self.assertAlmostEqual(length,100)
        with connect() as db:
            count,union_area=db.execute("""
              WITH original(source_id,geom) AS (VALUES
                ('osm:way:1',ST_MakeEnvelope(0,0,100,100,32640)),
                ('osm:way:1',ST_MakeEnvelope(0,0,100,100,32640)),
                ('osm:way:2',ST_MakeEnvelope(50,0,150,100,32640))),
              distinct_sources AS (SELECT DISTINCT ON (source_id) source_id,geom FROM original ORDER BY source_id)
              SELECT count(*),ST_Area(ST_UnaryUnion(ST_Collect(ST_Intersection(geom,ST_MakeEnvelope(0,0,100,100,32640)))))
              FROM distinct_sources
            """).fetchone()
        self.assertEqual(count,2);self.assertAlmostEqual(union_area,10000)
        from shapely.geometry import box
        self.assertAlmostEqual(buffer_area,box(0,0,100,100).buffer(100,quad_segs=8).area,places=6)


@unittest.skipUnless(os.environ.get('THERMA_REAL_CONTEXT')=='1','Requires retained approved data, never synthesized')
class ContextReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        planner,_=token('planner');cls.client=httpx.Client(timeout=40,headers={'Authorization':'Bearer '+planner})
        with connect() as db:
            cls.components={k:shape(json.loads(g)) for k,g in db.execute('SELECT component_id,ST_AsGeoJSON(geom,15) FROM therma.hotspot_component WHERE run_id=%s',(HOTSPOT,))}
            cls.aoi=shape(json.loads(db.execute('SELECT ST_AsGeoJSON(ST_Transform(geom,32640),15) FROM control.aoi_version WHERE id=%s',(AOI,)).fetchone()[0]))
            cls.objects=[(str(k),source,categories,shape(json.loads(g))) for k,source,categories,g in db.execute('SELECT id,source_id,categories,ST_AsGeoJSON(ST_Transform(geom,32640),15) FROM therma.urban_object WHERE run_id=%s',(CATALOGUE,))]
        cls.base=dict(projectId=PROJECT,aoiVersionId=AOI,hotspotRunId=HOTSPOT,catalogueRunId=CATALOGUE,componentId=sorted(cls.components)[0])

    @classmethod
    def tearDownClass(cls): cls.client.close()

    def test_actual_metric_context_matches_independent_geometry_and_deduplication(self):
        self.assertEqual(len(self.components),3);self.assertEqual(len(self.objects),5048)
        linear_ids={k for k,_,_,g in self.objects if g.geom_type in ['LineString','MultiLineString']}
        for component_id,geom in self.components.items():
            for radius in [0,100,300,500]:
                with self.subTest(component=component_id,buffer=radius):
                    params={**self.base,'componentId':component_id,'bufferMeters':radius,'limit':100}
                    r=self.client.get(API+'/spatial-context',params=params);self.assertEqual(r.status_code,200,r.text)
                    result=r.json();schema(result,'SpatialContext')
                    region=geom if not radius else geom.buffer(radius,quad_segs=8);covered=region.intersection(self.aoi)
                    selected={k:(source,categories,g.intersection(covered)) for k,source,categories,g in self.objects if g.intersects(covered)}
                    self.assertEqual(result['objectCount'],len(selected));self.assertEqual(len({v[0] for v in selected.values()}),len(selected))
                    self.assertAlmostEqual(result['coverage']['requestedAreaM2'],region.area,places=4)
                    self.assertAlmostEqual(result['coverage']['coveredAreaM2'],covered.area,places=4)
                    self.assertIsNone(result['coverage']['sourceCompletenessFraction'])
                    self.assertEqual(result['coverage']['completenessNullReason'],'OSM_COMPLETENESS_UNKNOWN')
                    rows=result['items'];cursor=result['nextCursor']
                    while cursor:
                        response=self.client.get(API+'/spatial-context',params={**params,'cursor':cursor});self.assertEqual(response.status_code,200,response.text);page=response.json();rows+=page['items'];cursor=page['nextCursor']
                    self.assertEqual(set(selected),{o['id'] for o in rows});self.assertEqual(len(rows),len(selected))
                    for row in rows:
                        g=selected[row['id']][2]
                        # Original source features are homogeneous point, line or polygon geometries.
                        expected_area=g.area
                        expected_length=sum(p.length for p in geometry_parts(g, ['LineString','MultiLineString'])) if row['id'] in linear_ids else 0
                        self.assertAlmostEqual(row['clippedAreaM2'],expected_area,places=4)
                        self.assertAlmostEqual(row['clippedLengthM'],expected_length,places=4)
                    expected_categories={cat for _,cats,_ in selected.values() for cat in cats}
                    self.assertEqual(expected_categories,{c['category'] for c in result['categories']})
                    for category in result['categories']:
                        values=[g for _,cats,g in selected.values() if category['category'] in cats]
                        self.assertEqual(category['objectCount'],len(values))
                        self.assertAlmostEqual(category['unionAreaM2'],unary_union([part for g in values for part in geometry_parts(g, ['Polygon','MultiPolygon'])]).area,places=4)
                        self.assertAlmostEqual(category['unionLengthM'],unary_union([part for k,(_,cats,g) in selected.items() if k in linear_ids and category['category'] in cats for part in geometry_parts(g, ['LineString','MultiLineString'])]).length,places=4)

    def test_provenance_limitations_cannot_be_promoted_and_backend_denies_restricted_release(self):
        c=self.client
        result=c.get(API+'/spatial-context',params=self.base).json()
        p=result['product'];self.assertEqual(p['state'],'EXPLORATORY');self.assertFalse(p['operationalUse'])
        self.assertEqual(p['reviewStatus'],'PENDING');self.assertEqual(p['independentValidation'],'NOT_PERFORMED')
        for source in p['provenance']:
            manifest=c.get(API+'/runs/'+source['runId']+'/manifest').json()
            self.assertEqual(source['sourceSummary'],manifest['result']['summary'])
        self.assertIn('NOT_ESTABLISHED',json.dumps(p));self.assertIn('historicalAlignment',json.dumps(p));self.assertIn('UNKNOWN',json.dumps(p))
        for purpose in ['SCIENTIFIC_RELEASE','OPERATIONAL_RELEASE']:
            r=c.get(API+'/spatial-context',params={**self.base,'purpose':purpose});self.assertEqual(r.status_code,409,r.text)
        r=c.get(API+'/spatial-context',params={**self.base,'purpose':'RESEARCH_EXPORT','state':'INDEPENDENTLY_VALIDATED'})
        self.assertEqual(r.status_code,200,r.text);self.assertEqual(r.json()['product']['state'],'EXPLORATORY')
        outsider,_=token('outsider')
        self.assertEqual(c.get(API+'/spatial-context',params=self.base,headers={'Authorization':'Bearer '+outsider}).status_code,404)
        for change,code in [({'bufferMeters':101},400),({'componentId':'a'*64},404),({'aoiVersionId':str(uuid.uuid4())},404),({'catalogueRunId':HOTSPOT},404),({'purpose':'VALIDATED'},400),({'limit':101},400)]:
            self.assertEqual(c.get(API+'/spatial-context',params={**self.base,**change}).status_code,code)

if __name__=='__main__':unittest.main(verbosity=2)
