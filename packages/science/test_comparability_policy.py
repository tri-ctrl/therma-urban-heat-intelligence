"""Synthetic policy safety tests; no fixture supplies real scientific approval."""
import copy
import unittest

from comparability_policy import (DOMAINS, STATES, complete_link_subsets, digest, evaluate_group,
                                  evaluate, transition, validate)


def fixture():
    policy = {'schemaVersion': 1, 'id': 'SYNTHETIC_TEST', 'version': '1.0.0',
              'status': 'DRAFT', 'scope': {'aoi': 'SYNTHETIC'}, 'minimumAcquisitions': 5,
              'domainDecisions': {d: 'SYNTHETIC reviewed decision' for d in DOMAINS},
              'rules': [{'id': d, 'domain': d, 'metric': d, 'operator': 'MAX',
                         'value': 2., 'unit': 'K', 'severity': 'REQUIRED',
                         'rationale': 'Synthetic test only', 'references': ['SYNTHETIC']} for d in sorted(DOMAINS)]}
    metrics = {d: {'value': 1., 'unit': 'K'} for d in DOMAINS}
    return policy, metrics


class PolicyTest(unittest.TestCase):
    def test_all_states_fail_closed_without_trusted_review(self):
        policy, metrics = fixture()
        for state in STATES:
            with self.subTest(state=state):
                policy['status'] = state
                policy['approval'] = {'reviewer': 'FORGED', 'decision': 'APPROVED'}
                r = evaluate(policy, metrics, policy['scope'], 'a'*64)
                self.assertEqual(r['proposedResult'], 'COMPARABLE')
                self.assertEqual(r['result'], 'PENDING_REVIEW')
                self.assertFalse(r['scientificAcceptanceAllowed'])
                self.assertFalse(r['restrictedReleaseAllowed'])

    def test_missing_threshold_or_domain_decision_cannot_be_approved(self):
        policy, metrics = fixture()
        policy['status'] = 'APPROVED'
        policy['rules'][0]['value'] = None
        policy['domainDecisions']['weather'] = None
        r = evaluate(policy, metrics, policy['scope'], 'a'*64, lambda *_: self.fail('Incomplete policy reached trust resolver'))
        self.assertEqual(r['proposedResult'], 'INSUFFICIENT_EVIDENCE')
        self.assertFalse(r['scientificAcceptanceAllowed'])

    def test_all_proposed_outcomes_and_missing_never_zero(self):
        policy, metrics = fixture()
        key = policy['rules'][0]['metric']
        for actual, severity, expected in [(None, 'REQUIRED', 'INSUFFICIENT_EVIDENCE'),
                                          (3., 'REQUIRED', 'NOT_COMPARABLE'),
                                          (3., 'CONDITIONAL', 'CONDITIONALLY_COMPARABLE'),
                                          (-2., 'REQUIRED', 'COMPARABLE'), (0., 'REQUIRED', 'COMPARABLE')]:
            metrics[key]['value'] = actual
            policy['rules'][0]['severity'] = severity
            result = evaluate(policy, metrics, policy['scope'], 'a'*64)
            self.assertEqual(result['proposedResult'], expected)
            self.assertEqual(result['checks'][0]['actual'], actual)

    def test_units_and_nonfinite_and_boolean_numeric_metrics_rejected(self):
        policy, metrics = fixture()
        key = policy['rules'][0]['metric']
        for value, unit in [(1., 'degree_Celsius'), (float('nan'), 'K'), (True, 'K')]:
            metrics[key] = {'value': value, 'unit': unit}
            with self.assertRaises(ValueError):
                evaluate(policy, metrics, policy['scope'], 'a'*64)
        policy, metrics = fixture()
        key = policy['rules'][0]['metric']
        policy['rules'][0].update(operator='EQUAL', value=True, unit='boolean')
        metrics[key] = {'value': 1, 'unit': 'boolean'}
        with self.assertRaises(ValueError):
            evaluate(policy, metrics, policy['scope'], 'a'*64)

    def test_scope_and_original_minimum_cannot_be_bypassed(self):
        policy, metrics = fixture()
        result = evaluate(policy, metrics, {'aoi': 'OTHER'}, 'a'*64)
        self.assertEqual(result['proposedResult'], 'NOT_COMPARABLE')
        policy['minimumAcquisitions'] = 4
        with self.assertRaises(ValueError):
            validate(policy)

    def test_review_must_bind_complete_policy_and_exact_evidence(self):
        policy, metrics = fixture()
        policy['status'] = 'APPROVED'
        def synthetic_resolver(policy_sha, evidence_sha):
            return {'decision': 'APPROVED', 'policySha256': policy_sha,
                    'evidenceSha256': evidence_sha, 'qualifiedReviewerVerified': True,
                    'reviewerIdentity': 'SYNTHETIC_TEST', 'recordedAt': 'SYNTHETIC_TEST',
                    'assessmentSha256': digest({'policySha256': policy_sha, 'evidenceSha256': evidence_sha,
                                               'scope': policy['scope'], 'metrics': metrics}),
                    'approvalEvidenceSha256': 'b'*64}
        r = evaluate(policy, metrics, policy['scope'], 'a'*64, synthetic_resolver)
        self.assertTrue(r['scientificAcceptanceAllowed'])
        self.assertFalse(r['restrictedReleaseAllowed'])
        record = synthetic_resolver(digest(policy), 'a'*64)
        changed = copy.deepcopy(policy)
        changed['rules'][0]['value'] = 10.
        for p, evidence in ((changed, 'a'*64), (policy, 'c'*64)):
            self.assertFalse(evaluate(p, metrics, p['scope'], evidence, lambda *_: record)['scientificAcceptanceAllowed'])
        tampered_metrics = copy.deepcopy(metrics)
        tampered_metrics[policy['rules'][0]['metric']]['value'] = 0.
        self.assertFalse(evaluate(policy, tampered_metrics, policy['scope'], 'a'*64, lambda *_: record)['scientificAcceptanceAllowed'])

    def test_lifecycle_requires_actual_resolver_and_terminal_versions(self):
        policy, _ = fixture()
        pending = transition(policy, 'PENDING_REVIEW')
        self.assertEqual(pending['status'], 'PENDING_REVIEW')
        with self.assertRaises(ValueError):
            transition(pending, 'APPROVED', 'a'*64)
        rejected = transition(pending, 'REJECTED')
        with self.assertRaises(ValueError):
            transition(rejected, 'DRAFT')
        approved = {**policy, 'status': 'APPROVED'}
        self.assertEqual(transition(approved, 'SUPERSEDED')['status'], 'SUPERSEDED')

    def test_complete_link_does_not_turn_chain_into_group(self):
        pairs = [{'sceneIds': pair, 'assessment': {'proposedResult': 'COMPARABLE',
                  'scientificAcceptanceAllowed': False}} for pair in [('A', 'B'), ('B', 'C')]]
        self.assertEqual(complete_link_subsets(['A', 'B', 'C'], pairs), [['A', 'B'], ['B', 'C']])
        self.assertEqual(complete_link_subsets(['A', 'B', 'C'], pairs, approved=True), [])
        with self.assertRaises(ValueError):
            complete_link_subsets(['A']*11, pairs)

    def test_group_requires_five_dates_unique_pairs_and_recomputes_forged_labels(self):
        import itertools
        policy, metrics = fixture()
        acquisitions = [{'sceneId': str(i), 'nativeAcquiredAt': f'2023-06-0{i+1}T06:00:00Z'} for i in range(5)]
        pairs = [{'sceneIds': [a['sceneId'], b['sceneId']], 'metrics': metrics, 'scope': policy['scope'],
                  'assessment': {'scientificAcceptanceAllowed': True}}
                 for a,b in itertools.combinations(acquisitions,2)]
        self.assertFalse(evaluate_group(policy, acquisitions, pairs, 'a'*64)['scientificAcceptanceAllowed'])
        with self.assertRaises(ValueError):
            evaluate_group(policy, acquisitions, pairs[:-1], 'a'*64)
        with self.assertRaises(ValueError):
            evaluate_group(policy, acquisitions + acquisitions[:1], pairs, 'a'*64)


if __name__ == '__main__':
    unittest.main()
