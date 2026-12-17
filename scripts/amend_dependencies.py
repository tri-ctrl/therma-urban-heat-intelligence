"""Explicit owner-authorized schema-2 to schema-3 roadmap amendment (ADR 0019).

Preserves original acceptance, evidence, statuses and depends_on audit edges.
Engineering verification is recorded separately after actual checks.
"""
import copy
import json
from check_status import ROOT, validate_state
from update_state import atomic_write


def edge(target, kind, phase, rationale):
    return dict(target=target, type=kind, phase=phase, rationale=rationale)


def migrate(original):
    if original['schema_version'] == 3:
        validate_state(original)
        return copy.deepcopy(original)
    validate_state(original)
    document = copy.deepcopy(original)
    document['schema_version'] = 3
    document['dependency_authorization'] = 'Project owner roadmap amendment, 2026-12-05; docs/adr/0019-dual-track-dependencies.md'
    document['gates'] = {
        'TH-012-E': dict(owner='TH-012', types=['ENGINEERING'], status='NOT_PERFORMED',
                        acceptance=['Durable exploratory A02, missing/negative/reference/persistence tests, scoped API/UI, atomic publication, provenance and regressions'],
                        evidence=[], blockers=[], dependencies=[edge(t, 'ENGINEERING', 'IMPLEMENTATION', 'Original A02 engineering prerequisite') for t in ['TH-009', 'TH-010']]),
        'TH-012-S': dict(owner='TH-012', types=['SCIENTIFIC_COMPARABILITY', 'SCIENTIFIC_REVIEW'], status='BLOCKED',
                        acceptance=['At least five real scientifically comparable scenes under qualified, versioned acquisition/weather review', 'Genuine matched-reference use requires contemporary matching evidence and separate approval; urban-relative alternative remains permitted'],
                        evidence=['docs/validation/TH-012-scientific-blocker.md', 'docs/validation/TH-012-comparability-evidence.json'],
                        blockers=['No approved weather/source/representativeness/time/antecedent policy or acquisition-level scientific review. Replay scripts/assess_comparability.py; scientificallyComparableScenes is null.'], dependencies=[]),
        'TH-012-V': dict(owner='TH-012', types=['INDEPENDENT_VALIDATION'], status='NOT_PERFORMED',
                        acceptance=['Suitable independent LST comparison matched in time and footprint; station air observations and software reproduction do not qualify'], evidence=[], blockers=[], dependencies=[]),
        'RELEASE-APPROVAL': dict(types=['RELEASE_APPROVAL'], status='BLOCKED', evidence=[],
                                 blockers=['No scientific or operational release authorization. Engineering permission is not release permission.'], dependencies=[]),
    }
    for target, owner, evidence in [
        ('DATA-HOTSPOTS', 'TH-012', 'docs/validation/TH-012.md'),
        ('DATA-URBAN', 'TH-013', 'docs/validation/TH-013.md'),
        ('DATA-THERMAL', 'TH-009', 'docs/validation/TH-009.md'),
        ('DATA-VEGETATION', 'TH-011', 'docs/validation/TH-011.md')]:
        document['gates'][target] = dict(owner=owner, types=['DATA_AVAILABLE'], status='AVAILABLE', evidence=[evidence], blockers=[], dependencies=[])
    document['gates']['RESEARCH-A02'] = dict(owner='TH-012', types=['EXPLORATORY_ALLOWED'], status='ALLOWED',
        evidence=['docs/adr/0016-a02-durable-exploratory-publication.md', document['dependency_authorization']], blockers=[], dependencies=[])
    for target, reason in [
        ('DATA-POPULATION', 'No licensed population-count grid published; population execution unavailable, facility software can proceed'),
        ('DATA-HEIGHT-FORCING', 'No suitable height/DSM and paired forcing evidence; actual shadow execution gated by adequate inputs'),
        ('DATA-IMPACT-CONTROLS', 'No approved comparable pre/post treated and control observations or pre-trend/confounding review')]:
        document['gates'][target] = dict(types=['DATA_AVAILABLE'], status='UNAVAILABLE', evidence=[], blockers=[reason], dependencies=[])
    for task in document['tasks']:
        n = int(task['id'][3:])
        if n == 12:
            task['completion_gates'] = ['TH-012-E', 'TH-012-S']
            task['validation_gate'] = 'TH-012-V'
        if n < 14:
            continue
        task['completion_scope'] = 'ENGINEERING; scientific execution and release are separately gated'
        task['mode'] = 'RESEARCH'
        task['dependencies'] = [edge(d+'-E' if d == 'TH-012' else d, 'ENGINEERING', 'IMPLEMENTATION',
            'Original functional prerequisite, implementation gate only') for d in task['depends_on']]
        for target in ({14: ['DATA-HOTSPOTS', 'DATA-URBAN'], 15: ['DATA-THERMAL', 'DATA-VEGETATION']}.get(n, [])):
            task['dependencies'].append(edge(target, 'DATA_AVAILABLE', 'IMPLEMENTATION', 'Verified retained real inputs; no reacquisition'))
        task['dependencies'].append(edge('RESEARCH-A02', 'EXPLORATORY_ALLOWED', 'IMPLEMENTATION', 'Research outputs must inherit limitations and provenance'))
        for kind, target in [('SCIENTIFIC_COMPARABILITY','TH-012-S'), ('SCIENTIFIC_REVIEW','TH-012-S'),
                             ('INDEPENDENT_VALIDATION','TH-012-V'), ('RELEASE_APPROVAL','RELEASE-APPROVAL')]:
            task['dependencies'].append(edge(target, kind, 'RELEASE', 'Required for scientific/operational release; does not authorize claims from engineering tests'))
        if n in (17,21,24):
            target = {17:'DATA-POPULATION',21:'DATA-HEIGHT-FORCING',24:'DATA-IMPACT-CONTROLS'}[n]
            task['dependencies'].append(edge(target, 'DATA_AVAILABLE', 'SCIENTIFIC_EXECUTION', 'Required only for the corresponding scientific calculation; missing inputs remain null with reasons'))
    validate_state(document)
    return document


if __name__ == '__main__':
    path = ROOT / 'docs/TASK_STATUS.json'
    atomic_write(path, json.dumps(migrate(json.loads(path.read_text())), indent=2) + '\n')
