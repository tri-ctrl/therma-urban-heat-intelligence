"""Opt-in retained real source integration; no ingestion or scientific approval."""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from assess_th012_science import POLICY, assess, sensitivity


@unittest.skipUnless(os.environ.get('THERMA_REAL_SCIENCE_REVIEW') == '1', 'Requires actual retained TH-012 source bundle')
class ScienceReviewReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = json.loads(POLICY.read_text())
        cls.result, cls.observations = assess(cls.policy)

    def test_exact_native_records_qa_and_all_pairs_reproduce(self):
        expected = json.loads((ROOT / 'docs/validation/TH-012-S/acquisition-assessment.json').read_text())
        self.assertEqual(self.result, expected)
        self.assertEqual(self.result['counts'], {'stationReports': 324, 'hourlyBackgroundValues': 840})
        self.assertEqual(len(self.result['pairs']), 10)
        self.assertEqual(len({tuple(sorted(p['sceneIds'])) for p in self.result['pairs']}), 10)
        for profile in self.result['acquisitions']:
            self.assertEqual(profile['gridEvidence']['validCells'], 708)
            self.assertEqual(profile['gridEvidence']['cells'], 1055)
            self.assertEqual(profile['gridEvidence']['missingReasons'], {'MIXED_AOI_BOUNDARY': 347})
            self.assertRegex(profile['nativeAcquiredAt'], r'\.\d{7}Z$')
        for pair in self.result['pairs']:
            self.assertEqual(pair['assessment']['result'], 'PENDING_REVIEW')
            self.assertFalse(pair['assessment']['scientificAcceptanceAllowed'])

    def test_real_sensitivity_reproduces_and_never_relaxes_five_dates(self):
        value = sensitivity(self.result, self.observations)
        self.assertEqual(value, json.loads((ROOT / 'docs/validation/TH-012-S/sensitivity-analysis.json').read_text()))
        cases = value['baselineAndReferenceCases']
        self.assertEqual(cases[0]['componentCells'], 13)
        self.assertEqual(cases[0]['componentCount'], 3)
        self.assertEqual(cases[0]['cellsWithPersistence'], 708)
        for case in cases[1:6]:
            self.assertEqual(case['cellsWithPersistence'], 0)
            self.assertTrue(all(v is None for v in case['persistenceByCell']))
            self.assertFalse(case['scientificAcceptanceAllowed'])

    def test_original_source_bundle_bytes_unchanged_by_replay(self):
        before = json.loads((ROOT / '.artifacts/TH-012-S/file-fingerprints-before.json').read_text())
        assess(self.policy)
        for path, checksum in before.items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), checksum, path)

    def test_native_cloud_qa_replay_preserves_exclusions_and_lineage(self):
        from assess_th012_native_qa import run
        report = run(recompute=True)
        self.assertEqual(report, json.loads((ROOT / 'docs/validation/TH-012-S/native-qa-assessment.json').read_text()))
        self.assertEqual([p['summary']['validCells'] for p in report['profiles']], [290, 322, 708, 708, 708])
        self.assertEqual(report['cellsWithPersistence'], 0)
        self.assertFalse(report['scientificAcceptanceAllowed'])
        self.assertTrue(all(c['persistence'] is None for c in report['candidateResult']['cells']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
