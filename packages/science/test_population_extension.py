"""Explicit SYNTHETIC edge cases and opt-in retained REAL source conservation."""
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
import numpy as np
from shapely.geometry import box, mapping, shape
from shapely.ops import transform
from population_source import inspect_native, native_cells, write_derivatives, PROJECT, PRODUCT
from population_analysis import summarize


def fixture(identifier, bounds, count):
    return {'id': identifier, 'geometry': mapping(box(*bounds)), 'count': count, 'nullReason': 'SYNTHETIC_NODATA' if count is None else None}


def synthetic(cells, geometry, thermal=None):
    return summarize(cells, mapping(geometry), thermal, input_crs='EPSG:6933', data_mode='SYNTHETIC')


class PopulationExtension(unittest.TestCase):
    def test_partial_adjacent_boundary_and_conservation(self):
        cells = [fixture('a', (0,0,100,100), 100), fixture('b', (100,0,200,100), 200)]
        left = synthetic(cells, box(0,0,75,100)); right = synthetic(cells, box(75,0,200,100))
        self.assertEqual(left['dataMode'], 'SYNTHETIC')
        self.assertEqual(left['knownContribution'],75)
        self.assertEqual(right['knownContribution'],225)
        self.assertEqual(left['knownContribution']+right['knownContribution'],300)
        clipped = synthetic(cells,box(-50,0,50,100))
        self.assertEqual(clipped['knownContribution'],50)
        self.assertEqual(clipped['outsideSourceAreaM2'],5000)
        self.assertIsNone(clipped['residentialPopulationProxy'])
        self.assertAlmostEqual(clipped['validCoverageFraction'],.5)

    def test_nodata_zero_and_outside_are_distinct(self):
        cells=[fixture('zero',(0,0,100,100),0),fixture('missing',(100,0,200,100),None)]
        zero=synthetic(cells,box(0,0,100,100));missing=synthetic(cells,box(100,0,200,100));outside=synthetic(cells,box(200,0,300,100))
        self.assertEqual(zero['residentialPopulationProxy'],0)
        self.assertEqual(zero['densityPerKm2ValidSupport'],0)
        self.assertIsNone(missing['knownContribution']);self.assertEqual(missing['nullReason'],'MISSING_SOURCE_COUNTS')
        self.assertIsNone(outside['knownContribution']);self.assertEqual(outside['nullReason'],'NO_POPULATION_COVERAGE')

    def test_invalid_geometry_and_crs_fail(self):
        cells=[fixture('a',(0,0,100,100),100)]
        for g in [{'type':'Polygon','coordinates':[[[0,0],[100,100],[0,100],[100,0],[0,0]]]}, mapping(box(0,0,0,0))]:
            with self.assertRaises(ValueError):summarize(cells,g,input_crs='EPSG:6933',data_mode='SYNTHETIC')
        with self.assertRaises(ValueError):summarize(cells,mapping(box(0,0,1,1)),input_crs='EPSG:3857')

    def test_joint_support_is_population_weighted_with_missing_and_zero(self):
        cells=[fixture('a',(0,0,100,100),100),fixture('b',(100,0,200,100),300),fixture('n',(200,0,300,100),None)]
        thermal=[{'id':'cool','geometry':mapping(box(0,0,100,100)),'value':30}, {'id':'warm','geometry':mapping(box(100,0,200,100)),'value':50}, {'id':'missing','geometry':mapping(box(200,0,300,100)),'value':60}]
        result=synthetic(cells,box(0,0,300,100),thermal)['thermalOverlap']
        self.assertEqual(result['populationWeightedObservedSurfaceTemperatureC'],45)
        self.assertEqual(result['populationOnJointSupport'],400)
        self.assertAlmostEqual(result['jointCoverageFraction'],2/3)
        thermal[1]['value']=None
        partial=synthetic(cells,box(0,0,300,100),thermal)['thermalOverlap']
        self.assertEqual(partial['populationOnJointSupport'],100)
        self.assertEqual(partial['populationOutsideJointSupport'],300)
        zero=synthetic([fixture('z',(0,0,100,100),0)],box(0,0,100,100),thermal)['thermalOverlap']
        self.assertEqual(zero['populationOnJointSupport'],0)
        self.assertIsNone(zero['populationWeightedObservedSurfaceTemperatureC'])

    def test_licence_is_explicit_local_only(self):
        self.assertTrue(PRODUCT['localResearchAllowed']);self.assertFalse(PRODUCT['redistributionAllowed']);self.assertFalse(PRODUCT['exportAllowed'])
        self.assertIn('ODbL',PRODUCT['license']);self.assertEqual(PRODUCT['referenceYear'],2020)


@unittest.skipUnless(os.environ.get('THERMA_RETAINED_POPULATION'), 'Opt-in retained REAL source only; no download')
class RealConservation(unittest.TestCase):
    def test_retained_real_native_conservation_and_derivatives(self):
        path=Path(os.environ['THERMA_RETAINED_POPULATION']);aoi_doc=json.loads(Path(os.environ['THERMA_POPULATION_AOI']).read_text());geometry=aoi_doc['geometry']
        import hashlib
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),PRODUCT['sha256'])
        values,profile,row,col=inspect_native(path,geometry)
        cells=native_cells(values,profile['transform'],row,col)
        # Native sum is independent of geometry allocation and accumulated in float64.
        native_sum=float(values.astype('float64').sum())
        from population_equal_area import allocate_counts
        meta={**PRODUCT,'crs':'EPSG:6933','sourceId':PRODUCT['productId'],'sourceTimestamp':'2020'}
        full=allocate_counts(cells,[{'id':c['id'],'geometry':c['geometry']} for c in cells],meta)
        self.assertAlmostEqual(native_sum,full['allocatedKnownTotal'],places=8)
        aoi=transform(PROJECT,shape(geometry));whole=summarize(cells,mapping(aoi),input_crs='EPSG:6933')
        geographic=summarize(cells,geometry)
        self.assertAlmostEqual(whole['knownContribution'],geographic['knownContribution'],places=8)
        minx,miny,maxx,maxy=aoi.bounds;middle=(minx+maxx)/2
        halves=[aoi.intersection(box(minx-1,miny-1,middle,maxy+1)),aoi.intersection(box(middle,miny-1,maxx+1,maxy+1))]
        parts=[summarize(cells,mapping(h),input_crs='EPSG:6933') for h in halves]
        allocated=math.fsum(p['knownContribution'] for p in parts)
        self.assertAlmostEqual(allocated,whole['knownContribution'],places=8)
        self.assertAlmostEqual(whole['validCoverageFraction'],.920679,places=5)
        self.assertEqual(whole['method']['areaCrs'],'EPSG:6933')
        self.assertIsNone(whole['residentialPopulationProxy'])
        with tempfile.TemporaryDirectory() as directory:
            outputs,summary=write_derivatives(path,geometry,directory)
            self.assertEqual(len(outputs),2)
            import rasterio
            with rasterio.open(outputs[0][0]) as display:
                published_cells=native_cells(display.read(1,masked=True),display.transform,row,col)
                published_aoi=summarize(published_cells,geometry)
            self.assertAlmostEqual(published_aoi['knownContribution'],whole['knownContribution'],places=8)
            self.assertTrue(all(c['sourcePixelsUnchanged'] and c['sourceMasksUnchanged'] and c['overviewResampling']=='NEAREST' for _,c in outputs))
        if os.environ.get('THERMA_POPULATION_SELECTION'):
            selected=json.loads(Path(os.environ['THERMA_POPULATION_SELECTION']).read_text())
            edge=summarize(cells,selected['geometry'],selected['thermal'])
            self.assertGreater(edge['requestedAreaM2'],0)
            self.assertIsNotNone(edge['thermalOverlap'])
        evidence={'dataMode':'REAL','sourceSha256':PRODUCT['sha256'],'nativeWindowCountTotal':native_sum,'allocatedFullNativeSupport':full['allocatedKnownTotal'],
                  'fullNativeConservationError':full['allocatedKnownTotal']-native_sum,'aoiKnownContribution':whole['knownContribution'],
                  'adjacentPartitionKnownTotal':allocated,'partitionError':allocated-whole['knownContribution'],'aoiSummary':whole,'derivativeSummary':summary}
        if os.environ.get('THERMA_POPULATION_EVIDENCE'):
            Path(os.environ['THERMA_POPULATION_EVIDENCE']).write_text(json.dumps(evidence,indent=2)+'\n')
