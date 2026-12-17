"""Explicit SYNTHETIC geometry/count fixtures; never real population evidence."""
import unittest
from shapely.geometry import box, mapping
from population import allocate_counts

META = {'semanticType':'POPULATION_COUNT','crs':'EPSG:32640','sourceId':'SYNTHETIC_FIXTURE',
        'sourceTimestamp':'SYNTHETIC_NO_REAL_OBSERVATION','license':'SYNTHETIC_TEST_ONLY','nativeResolution':'200 m fixture'}


def cell(identifier, bounds, count=100):
    return {'id':identifier,'geometry':mapping(box(*bounds)), 'count':count,
            'nullReason':'SYNTHETIC_SOURCE_MISSING' if count is None else None}


class PopulationConservation(unittest.TestCase):
    def test_count_conservation_across_resolution_and_partial_aoi(self):
        source = [cell('s',(0,0,200,100),100)]
        targets = [cell('a',(0,0,100,100)),cell('b',(100,0,200,100))]
        full = allocate_counts(source,targets,META)
        self.assertEqual([c['residentialPopulationProxy'] for c in full['cells']],[50,50])
        self.assertEqual(full['knownSourceTotal'],100)
        self.assertEqual(full['allocatedKnownTotal'],100)
        self.assertEqual(full['unallocatedKnownTotal'],0)
        partial = allocate_counts(source,targets[:1],META)
        self.assertEqual(partial['allocatedKnownTotal'],50)
        self.assertEqual(partial['unallocatedKnownTotal'],50)
        self.assertEqual(partial['sourceMetadata'],META)

    def test_missing_zero_and_partial_support_are_distinct(self):
        sources=[cell('zero',(0,0,100,100),0),cell('missing',(100,0,200,100),None)]
        targets=[cell('zero',(0,0,100,100)),cell('unknown',(100,0,200,100)),
                 cell('partial',(200,0,300,100)),cell('outside',(300,0,400,100))]
        result=allocate_counts(sources+[cell('half',(200,0,250,100),20)],targets,META)
        self.assertEqual(result['cells'][0]['residentialPopulationProxy'],0)
        self.assertIsNone(result['cells'][1]['residentialPopulationProxy'])
        self.assertEqual(result['cells'][1]['nullReason'],'MISSING_SOURCE_COUNTS')
        self.assertIsNone(result['cells'][2]['residentialPopulationProxy'])
        self.assertEqual(result['cells'][2]['knownContribution'],20)
        self.assertEqual(result['cells'][2]['nullReason'],'PARTIAL_POPULATION_COVERAGE')
        self.assertEqual(result['cells'][3]['nullReason'],'NO_POPULATION_COVERAGE')

    def test_density_overlap_bad_counts_and_missing_lineage_fail_closed(self):
        source=[cell('source',(0,0,200,100))];target=[cell('target',(0,0,100,100))]
        for changes in [{'semanticType':'POPULATION_DENSITY'},{'license':''},{'sourceTimestamp':''},{'crs':'EPSG:4326'}]:
            with self.assertRaises(ValueError):allocate_counts(source,target,{**META,**changes})
        with self.assertRaises(ValueError):allocate_counts(source,target+[cell('overlap',(50,0,150,100))],META)
        with self.assertRaises(ValueError):allocate_counts(source+[cell('overlap',(50,0,250,100))],target,META)
        for value in [-1,float('nan'),True]:
            with self.assertRaises(ValueError):allocate_counts([cell('s',(0,0,100,100),value)],target,META)
