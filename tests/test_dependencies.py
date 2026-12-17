"""Dual-track graph regression. Fixture gates never assert scientific acceptance."""
import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from check_status import ROOT, validate_state, ready_tasks, unmet_dependencies
from amend_dependencies import migrate


class DependenciesTests(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((ROOT / 'docs/TASK_STATUS.json').read_text())
        # Deterministic amendment checkpoint, regardless of later engineering/data availability.
        self.doc['gates']['DATA-POPULATION'].update(status='UNAVAILABLE', evidence=[], blockers=['SYNTHETIC missing-data fixture'])
        for t in self.doc['tasks'][13:]:
            t.update(status='pending', evidence=[], blockers=[])
        self.doc['gates']['TH-012-E'].update(status='COMPLETED', evidence=['SYNTHETIC test verification'])

    def task(self, task_id):
        return next(t for t in self.doc['tasks'] if t['id'] == task_id)

    def test_engineering_gate_unblocks_research_without_scientific_acceptance(self):
        self.assertEqual([t['id'] for t in ready_tasks(self.doc)], ['TH-014'])
        self.assertEqual(self.task('TH-012')['status'], 'blocked')
        self.assertEqual(self.doc['gates']['TH-012-S']['status'], 'BLOCKED')
        self.task('TH-014')['status'] = 'in_progress'
        validate_state(self.doc)
        self.assertEqual(len(unmet_dependencies(self.doc, 'TH-014', 'RELEASE')), 4)

    def test_missing_scientific_evidence_fails_closed(self):
        self.doc['gates']['TH-012-S'].update(status='APPROVED', evidence=[])
        with self.assertRaisesRegex(ValueError, 'evidence'):
            validate_state(self.doc)

    def test_no_false_parent_completion_or_dependency_bypass(self):
        self.task('TH-012').update(status='completed', blockers=[])
        with self.assertRaisesRegex(ValueError, 'completion gate'):
            validate_state(self.doc)
        self.task('TH-012')['status'] = 'blocked'
        self.task('TH-012')['blockers'] = ['test reproduction']
        self.task('TH-014')['dependencies'] = []
        with self.assertRaisesRegex(ValueError, 'bypass'):
            validate_state(self.doc)

    def test_all_edge_types_are_checked_and_cycles_cross_gate_boundaries(self):
        self.doc['gates']['TH-012-E']['dependencies'].append(dict(target='TH-014',type='ENGINEERING',phase='IMPLEMENTATION',rationale='SYNTHETIC cycle'))
        with self.assertRaisesRegex(ValueError, 'cycle'):
            validate_state(self.doc)
        self.doc['gates']['TH-012-E']['dependencies'].pop()
        self.task('TH-014')['dependencies'][0]['type'] = 'SCIENCE_BYPASS'
        with self.assertRaisesRegex(ValueError, 'invalid typed'):
            validate_state(self.doc)

    def test_legacy_completed_tasks_and_acceptance_are_preserved(self):
        legacy = copy.deepcopy(self.doc)
        legacy['schema_version'] = 2
        legacy.pop('gates'); legacy.pop('dependency_authorization')
        for t in legacy['tasks']:
            for key in ['dependencies','completion_scope','completion_gates','validation_gate','mode']:
                t.pop(key,None)
        migrated = migrate(legacy)
        for old,new in zip(legacy['tasks'],migrated['tasks']):
            for key in ['id','title','acceptance','status','evidence','blockers','depends_on']:
                self.assertEqual(old[key],new[key])
        self.assertEqual(migrate(migrated), migrated)
        self.assertEqual([t['id'] for t in ready_tasks(legacy)], [])

    def test_independent_data_gates_block_scientific_execution_only(self):
        self.assertEqual(unmet_dependencies(self.doc, 'TH-017', 'SCIENTIFIC_EXECUTION')[0]['target'], 'DATA-POPULATION')
        self.doc['gates']['TH-012-E']['status'] = 'NOT_PERFORMED'
        self.assertEqual(ready_tasks(self.doc), [])

    def test_invalid_gate_type_cannot_unlock_engineering(self):
        self.doc['gates']['TH-012-E']['status'] = 'APPROVED'
        with self.assertRaisesRegex(ValueError, 'status does not satisfy'):
            validate_state(self.doc)
