"""Offline tests against retained real metadata; no fabricated scientific approval."""
import gzip
import io
import json
import os
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from improve_th012_evidence import OUT, OLD, RAW, inventory, weather, references, robustness, agreement, antecedent_support


class MissingClassification(unittest.TestCase):
    def test_unsupported_classification_is_unknown_not_zero_agreement(self):
        # Explicit SYNTHETIC comparison fixture, never attached to a real project.
        a = {'components': [['SYNTHETIC_CELL']], 'persistenceByCell': [1.]}
        b = {'components': [], 'persistenceByCell': [None]}
        result = agreement(a, b, ['SYNTHETIC_CELL'])
        self.assertIsNone(result['membershipJaccard'])
        self.assertIsNone(result['classificationAgreementFraction'])
        self.assertEqual(result['hotspotMembersRemoved'], [])
        self.assertEqual(result['unsupportedCells'], ['SYNTHETIC_CELL'])


@unittest.skipUnless(os.environ.get('THERMA_REAL_TARGETED_EVIDENCE') == '1', 'Requires retained real catalogue/weather bundle')
class TargetedRealEvidence(unittest.TestCase):
    def test_all_reports_replay_offline_without_promoting_any_science(self):
        inv = inventory()
        for name, value in [('acquisition-inventory', inv), ('meteorological-completeness', weather()),
                            ('reference-evidence', references(inv)), ('classification-agreement', robustness())]:
            self.assertEqual(value, json.loads((OUT / (name + '.json')).read_text()))
            self.assertFalse(value['scientificAcceptanceAllowed'])
        self.assertEqual(len(inv['items']), 563)
        self.assertTrue(inv['paginationComplete'])
        self.assertEqual(sum(r['nativeMetadataReceipt'] is not None for r in inv['items']), 4)
        for row in inv['items']:
            self.assertIn(row['catalogueAcquiredAtUtc'][5:7], ['06', '07', '08', '09'])
            if not row['retainedLSTRunId']:
                self.assertIsNone(row['validAoiCoverageFraction'])
                self.assertIn('NO_IMAGE_DOWNLOAD', row['processingDecision'])
        original = json.loads((ROOT / 'docs/validation/TH-012-S/acquisition-assessment.json').read_text())
        self.assertEqual(len(original['pairs']), 10)
        for pair in original['pairs']:
            self.assertEqual(pair['assessment']['result'], 'PENDING_REVIEW')
            self.assertEqual(pair['assessment']['proposedResult'], 'INSUFFICIENT_EVIDENCE')

    def test_annual_archive_precipitation_absence_independently_checked(self):
        result = weather()
        self.assertEqual(result['retainedCounts'], {'stationReports':324, 'hourlyBackgroundValues':840})
        for station in result['stations']:
            short = station['stationId'][:6]
            # Independent count from original archive, including complete ADD text.
            with gzip.GzipFile(fileobj=io.BytesIO((OLD / f'noaa-isd-{short}.raw').read_bytes())) as stream:
                summer = [line for line in stream if b'20230601' <= line[15:23] <= b'20230930']
            self.assertGreater(len(summer), 3000)
            self.assertEqual(sum(len(re.findall(rb'AA[1-4]\d{6}[0-9A-Z]{2}', line[105:].split(b'REM')[0])) for line in summer), 0)
            fields = station['annualPrecipitationFields']
            self.assertGreater(len(fields), 0)
            self.assertEqual(sum(v['precipitationFieldCount'] for k,v in station['dailyAvailability'].items() if '2023-06-01' <= k <= '2023-09-30'), 0)
            self.assertGreater(len(station['annualPositionAndElevationCounts']), 1)
            self.assertIsNone(station['sensorHeightsMeters'])
            self.assertEqual(station['representativeness'], 'NOT_ESTABLISHED')

    def test_exact_membership_changes_and_unknown_support(self):
        data = robustness()
        cases = {c['id']:c for c in data['cases']}
        for pair in data['pairwiseAgreement']:
            a, b = [cases[pair[k]] for k in ('from', 'to')]
            supported = [(cell, x, y) for cell,x,y in zip(data['cellIds'], a['classificationByCell'], b['classificationByCell']) if x is not None and y is not None]
            self.assertEqual(pair['hotspotMembersAdded'], sorted(c for c,x,y in supported if y and not x))
            self.assertEqual(pair['hotspotMembersRemoved'], sorted(c for c,x,y in supported if x and not y))
            if not supported:
                self.assertIsNone(pair['classificationAgreementFraction'])
                self.assertIsNone(pair['membershipJaccard'])
        self.assertEqual(data['missingData']['originalBoundaryCells'], 347)

    def test_within_day_antecedent_support_keeps_actual_records_and_no_window(self):
        result=antecedent_support()
        self.assertEqual(result,json.loads((OUT / 'antecedent-weather-support.json').read_text()))
        self.assertEqual(len(result['acquisitions']),5)
        for acquisition in result['acquisitions']:
            self.assertEqual(len(acquisition['stations']),2)
            for station in acquisition['stations']:
                self.assertIsNone(station['scientificallyRequiredAntecedentWindow'])
                self.assertGreater(len(station['reports']),0)
                for record in station['reports']:
                    self.assertLess(record['offsetSeconds'],0)
                    self.assertEqual(record['observedAtUtc'][:10],acquisition['nativeAcquiredAt'][:10])
                    self.assertIn('providerQualityCode',record['windDirection'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
