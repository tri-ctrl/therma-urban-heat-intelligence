"""Retained real provider-byte integration, offline and read-only (no scientific approval).

THERMA_REAL_COMPARABILITY_EVIDENCE=1 python3 -m unittest discover
    -s tests/integration -p check_comparability_evidence.py -v
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from assess_comparability import run

BUNDLE = ROOT / '.artifacts/TH-012/scientific-blocker'


@unittest.skipUnless(os.environ.get('THERMA_REAL_COMPARABILITY_EVIDENCE') == '1',
                     'Requires retained real evidence bundle, never synthesized')
class ComparabilityReal(unittest.TestCase):
    def test_offline_reproduction_matches_full_report_without_touching_originals(self):
        report = json.loads((BUNDLE / 'comparability.json').read_text())
        originals = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (BUNDLE / 'originals').iterdir()}
        self.assertEqual(run(BUNDLE), report)
        self.assertEqual(run(BUNDLE), report)
        self.assertEqual(originals, {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (BUNDLE / 'originals').iterdir()})
        self.assertEqual(len(originals), 10)
        self.assertTrue(all(key == value for key, value in originals.items()))

    def test_all_acquisitions_have_actual_station_reports_and_coarse_hourly_context(self):
        report = run(BUNDLE)
        self.assertEqual([a['nativeAcquiredAt'] for a in report['acquisitions']], [
            '2023-06-04T06:46:01.6110179Z', '2023-06-20T06:45:53.8289810Z',
            '2023-08-23T06:46:25.5204680Z', '2023-09-08T06:46:35.8612840Z',
            '2023-09-24T06:46:36.6541780Z'])
        total = 0
        for acquisition in report['acquisitions']:
            self.assertEqual(len(acquisition['stations']), 2)
            for station in acquisition['stations']:
                self.assertGreater(station['dayRecordCount'], 0)
                total += station['dayRecordCount']
                self.assertEqual(station['evidenceClass'], 'OBSERVED')
                self.assertIsNone(station['sensorHeightsMeters'])
                self.assertTrue(any(r['labelOffsetSeconds'] < 0 for r in station['records']))
                self.assertTrue(any(r['labelOffsetSeconds'] > 0 for r in station['records']))
                self.assertTrue(all('providerQualityCode' in r['airTemperature'] for r in station['records']))
            for variable in acquisition['power']['variablesAroundAcquisition'].values():
                self.assertEqual(variable['evidenceClass'], 'MODELLED')
                self.assertEqual(len(variable['records']), 2)
                self.assertGreaterEqual(variable['gridDegreesLatitudeLongitude'][0], .5)
        self.assertEqual(total, 324)
        self.assertEqual(report['assessment']['taskStatus'], 'blocked')
        self.assertIsNone(report['assessment']['scientificallyComparableScenes'])
        self.assertFalse(report['assessment']['TH014Eligible'])
        self.assertEqual(report['assessment']['independentValidation'], 'NOT_PERFORMED')

    def test_http200_migration_pages_are_retained_but_not_used_as_data(self):
        report = run(BUNDLE)
        rejected = [r for r in report['retrievals'] if '/data/global-hourly/access/' in r['url']]
        self.assertEqual(len(rejected), 2)
        for receipt in rejected:
            self.assertEqual(receipt['httpStatus'], 200)
            self.assertIn('text/html', receipt['contentType'])
            self.assertNotIn(receipt['sha256'], [s['sourceSha256'] for a in report['acquisitions'] for s in a['stations']])
        self.assertEqual(report['publishedExploratorySummary']['componentCount'], 3)
        self.assertEqual(report['publishedExploratorySummary']['componentCells'], 13)
        self.assertEqual(report['publishedExploratorySummary']['cellsWithPersistence'], 708)


if __name__ == '__main__':
    unittest.main(verbosity=2)
