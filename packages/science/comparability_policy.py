"""Comparability policy 1.0.0; review claims are never trusted from input JSON.

Pure, bounded evaluation for research. The calling service must resolve an actual
qualified review from its trusted store before acceptance. No such store is
configured by the offline CLI. Restricted release remains a separate backend gate.
"""
import hashlib
import itertools
import math
import re

from comparability_evidence import canonical, utc

VERSION = '1.0.0'
STATES = {'DRAFT', 'PENDING_REVIEW', 'APPROVED', 'REJECTED', 'SUPERSEDED'}
RESULTS = {'COMPARABLE', 'CONDITIONALLY_COMPARABLE', 'NOT_COMPARABLE',
           'INSUFFICIENT_EVIDENCE', 'PENDING_REVIEW'}
DOMAINS = {'sourceQA', 'representativeness', 'temporalAlignment', 'weather',
           'antecedentConditions', 'referenceStability', 'sampling', 'uncertainty'}
TRANSITIONS = {'DRAFT': {'PENDING_REVIEW'},
               'PENDING_REVIEW': {'DRAFT', 'APPROVED', 'REJECTED'},
               'APPROVED': {'SUPERSEDED'}, 'REJECTED': set(), 'SUPERSEDED': set()}


def digest(document):
    return hashlib.sha256(canonical(document).encode()).hexdigest()


def validate(policy):
    if (policy.get('schemaVersion') != 1 or policy.get('status') not in STATES
            or not re.fullmatch(r'\d+\.\d+\.\d+', policy.get('version', ''))
            or not policy.get('id') or not policy.get('scope')):
        raise ValueError('Versioned scoped comparability policy required')
    if type(policy.get('minimumAcquisitions')) is not int or not 5 <= policy['minimumAcquisitions'] <= 20:
        raise ValueError('Original minimum five acquisitions cannot be relaxed')
    rules = policy.get('rules')
    if not isinstance(rules, list) or not 1 <= len(rules) <= 64:
        raise ValueError('Bounded explicit rules required')
    seen = set()
    for rule in rules:
        if (not rule.get('id') or rule['id'] in seen or rule.get('domain') not in DOMAINS
                or rule.get('operator') not in {'MAX', 'MIN', 'EQUAL'}
                or rule.get('severity') not in {'REQUIRED', 'CONDITIONAL'}
                or not rule.get('metric') or not rule.get('unit')
                or not rule.get('rationale') or not rule.get('references')):
            raise ValueError('Unique justified, unit-bearing policy rules required')
        value = rule.get('value')
        if rule['operator'] != 'EQUAL' and value is not None and (
                isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value)):
            raise ValueError('Finite numeric rule threshold or explicit null required')
        seen.add(rule['id'])
    if {r['domain'] for r in rules} != DOMAINS:
        raise ValueError('Rules must cover every scientific comparability domain')
    decisions = policy.get('domainDecisions', {})
    if set(decisions) != DOMAINS or any(v is not None and (not isinstance(v, str) or not v.strip()) for v in decisions.values()):
        raise ValueError('Every scientific domain needs an explicit decision or null')


def incomplete(policy):
    validate(policy)
    return (['UNSET_RULE:' + r['id'] for r in policy['rules'] if r.get('value') is None]
            + ['UNREVIEWED_DOMAIN:' + k for k, v in sorted(policy['domainDecisions'].items()) if v is None])


def trusted_review(policy, evidence_sha, resolver, assessment_sha=None):
    """Resolver is server-owned, never loaded from a policy, request or CLI flag."""
    if policy['status'] != 'APPROVED' or incomplete(policy) or resolver is None:
        return False
    record = resolver(digest(policy), evidence_sha)
    return (isinstance(record, dict) and record.get('decision') == 'APPROVED'
            and record.get('policySha256') == digest(policy)
            and record.get('evidenceSha256') == evidence_sha
            and record.get('qualifiedReviewerVerified') is True
            and bool(record.get('reviewerIdentity')) and bool(record.get('recordedAt'))
            and bool(re.fullmatch('[0-9a-f]{64}', record.get('approvalEvidenceSha256', '')))
            and (assessment_sha is None or record.get('assessmentSha256') == assessment_sha))


def transition(policy, target, evidence_sha=None, resolver=None):
    validate(policy)
    if target not in TRANSITIONS[policy['status']]:
        raise ValueError('Invalid policy lifecycle transition; revise with a new version')
    candidate = {**policy, 'status': target}
    if target == 'APPROVED' and not trusted_review(candidate, evidence_sha, resolver):
        raise ValueError('Complete policy and trusted qualified review of exact evidence required')
    return candidate


def evaluate(policy, metrics, scope, evidence_sha, resolver=None):
    validate(policy)
    if not re.fullmatch('[0-9a-f]{64}', evidence_sha):
        raise ValueError('Exact assessment evidence digest required')
    failures, conditions, missing, checks = [], [], [], []
    if scope != policy['scope']:
        failures.append('OUTSIDE_POLICY_SCOPE')
    for rule in policy['rules']:
        metric = metrics.get(rule['metric'])
        actual = metric.get('value') if isinstance(metric, dict) else None
        target = rule.get('value')
        if actual is None or target is None:
            outcome = 'MISSING'
            missing.append(rule['id'] + (':UNSET_POLICY' if target is None else ':MISSING_EVIDENCE'))
        elif (metric.get('unit') != rule['unit'] or isinstance(actual, (list, dict))
              or (rule['operator'] == 'EQUAL' and isinstance(target, bool) and type(actual) is not bool)
              or (rule['operator'] != 'EQUAL' and (isinstance(actual, bool)
                  or not isinstance(actual, (int, float)) or not math.isfinite(actual)))):
            raise ValueError('Metric units/type differ from policy')
        else:
            passed = (actual <= target if rule['operator'] == 'MAX' else
                      actual >= target if rule['operator'] == 'MIN' else actual == target)
            outcome = 'PASS' if passed else 'FAIL'
            if not passed:
                (failures if rule['severity'] == 'REQUIRED' else conditions).append(rule['id'])
        checks.append({'ruleId': rule['id'], 'actual': actual, 'proposedLimit': target,
                       'unit': rule['unit'], 'outcome': outcome})
    missing.extend(incomplete(policy))
    proposed = ('NOT_COMPARABLE' if failures else 'INSUFFICIENT_EVIDENCE' if missing else
                'CONDITIONALLY_COMPARABLE' if conditions else 'COMPARABLE')
    assessment_sha = digest({'policySha256': digest(policy), 'evidenceSha256': evidence_sha,
                             'scope': scope, 'metrics': metrics})
    approved = trusted_review(policy, evidence_sha, resolver, assessment_sha)
    # Rejected/superseded versions retain diagnostic checks but cannot classify operationally.
    result = proposed if approved else 'PENDING_REVIEW'
    return {'engineVersion': VERSION, 'policyId': policy['id'], 'policyVersion': policy['version'],
            'policyStatus': policy['status'], 'policySha256': digest(policy),
            'evidenceSha256': evidence_sha, 'result': result, 'proposedResult': proposed,
            'assessmentSha256': assessment_sha,
            'reasons': sorted(set(failures + conditions + missing)), 'checks': checks,
            'scientificAcceptanceAllowed': approved and proposed == 'COMPARABLE',
            'restrictedReleaseAllowed': False, 'independentValidation': 'NOT_PERFORMED'}


def complete_link_subsets(scene_ids, pair_results, approved=False):
    """Exhaustive bounded cliques; connected chains do not establish group comparability."""
    if not 1 <= len(scene_ids) <= 10 or len(set(scene_ids)) != len(scene_ids):
        raise ValueError('One to ten unique acquisitions required for bounded subset audit')
    allowed = {frozenset(p['sceneIds']) for p in pair_results
               if (p['assessment']['scientificAcceptanceAllowed'] if approved else
                   p['assessment']['proposedResult'] == 'COMPARABLE')}
    groups = []
    for size in range(len(scene_ids), 1, -1):
        for group in itertools.combinations(sorted(scene_ids), size):
            if all(frozenset(pair) in allowed for pair in itertools.combinations(group, 2)):
                if not any(set(group) <= set(existing) for existing in groups):
                    groups.append(list(group))
    return groups


def evaluate_group(policy, acquisitions, pairs, evidence_sha, resolver=None):
    """No pair label or small favourable subset can close the original five-date gate."""
    validate(policy)
    if not 1 <= len(acquisitions) <= 10:
        raise ValueError('Bounded acquisition group required')
    ids = [a['sceneId'] for a in acquisitions]
    dates = [utc(a['nativeAcquiredAt']).date().isoformat() for a in acquisitions]
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate acquisitions cannot supply temporal evidence')
    group_pairs = [p for p in pairs if set(p['sceneIds']) <= set(ids)]
    expected = {frozenset(p) for p in itertools.combinations(ids, 2)}
    if len(group_pairs) != len(expected) or {frozenset(p['sceneIds']) for p in group_pairs} != expected:
        raise ValueError('Complete, unique pair evidence required')
    assessments = [evaluate(policy, p['metrics'], p['scope'], evidence_sha, resolver) for p in group_pairs]
    enough = len(set(dates)) >= policy['minimumAcquisitions']
    accepted = enough and bool(assessments) and all(a['scientificAcceptanceAllowed'] for a in assessments)
    return {'uniqueAcquisitions': len(ids), 'uniqueDates': len(set(dates)),
            'minimumAcquisitions': policy['minimumAcquisitions'],
            'scientificAcceptanceAllowed': accepted, 'restrictedReleaseAllowed': False,
            'reason': None if accepted else 'FIVE_DATE_COMPLETE_LINK_QUALIFIED_APPROVAL_NOT_ESTABLISHED'}
