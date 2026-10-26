from copy import deepcopy
import json
from pathlib import Path
import re

from explainer_core.app_client import AppLLMClient
from explainer_core.llm_client import FakeLLMClient
from explainer_core.pipeline import explain
from explainer_core.validation import walk

ROOT = Path(__file__).resolve().parents[1]


def schema_for(idea):
    name = 'critical_path' if idea == '4.09' else 'change_coverage'
    return json.loads((ROOT / 'schemas' / (name + '.schema.json')).read_text(encoding='utf-8'))


def quotable(facts):
    """Precalculate acceptable rounded forms; the model never converts units."""
    result = deepcopy(facts)
    values = set()
    for path, value in walk(facts):
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            values.update(round(value, precision) for precision in (0, 1, 2, 3))
            if path and str(path[-1]).endswith('_s'):
                values.update(round(value / 60, precision) for precision in (0, 1, 2, 3))
    result['quoted_numeric_values'] = sorted(values)
    result['quoted_minutes'] = {'.'.join(map(str, path)): value / 60 for path, value in walk(facts)
                                if path and str(path[-1]).endswith('_s') and isinstance(value, (int, float)) and not isinstance(value, bool)}
    return result


def domain_errors(idea, value, facts):
    errors = []
    def fail(reason):
        errors.append({'type': 'reference', 'reason': reason})
    if idea == '4.09':
        for row in value['bottlenecks']:
            if row['job_id'] not in facts.get('jobs', {}):
                fail('unknown_job_id')
            elif 'JOB-' + row['job_id'] not in row['evidence_ids']:
                fail('unlinked_job_evidence')
        actions = {a['action_id']: a for a in facts.get('candidate_actions', [])}
        for row in value['recommendations']:
            if row['action_id'] not in actions:
                fail('unknown_action_id')
            elif not set(actions[row['action_id']]['evidence_ids']) <= set(row['evidence_ids']):
                fail('unlinked_action_evidence')
        for job in facts.get('low_confidence_jobs', []):
            if not any(job in caveat for caveat in value['caveats']):
                fail('low_confidence_job_not_in_caveats')
    else:
        gaps = {g['gap_id']: g for g in facts.get('gaps', [])}
        for row in value['untested_behaviors'] + value['test_suggestions']:
            gap = gaps.get(row['gap_id'])
            if not gap:
                fail('unknown_gap_id')
                continue
            if 'target_file' in row and row['target_file'] != gap['file']:
                fail('unknown_or_unlinked_target_file')
            if 'evidence_ids' in row and row['gap_id'] not in row['evidence_ids']:
                fail('unlinked_gap_evidence')
    # Explicit textual reference syntax is checked even inside explanatory prose.
    texts = [node for _, node in walk(value) if isinstance(node, str)]
    all_text = '\n'.join(texts)
    allowed_ids = set(facts.get('evidence_ids', [])) | set(facts.get('jobs', {}))
    for identifier in re.findall(r'\b(?:ACT|GAP)-\d+\b', all_text):
        if identifier not in allowed_ids:
            fail('unknown_identifier_in_text')
    allowed_files = {g['file'] for g in facts.get('gaps', [])}
    allowed_files.update(p for g in facts.get('gaps', []) for p in g['existing_tests'])
    for path in re.findall(r'(?<![\w/])(?:[\w.-]+/)*[\w.-]+\.(?:py|java|js|ts|go|rs|cpp|c|cs|rb)\b', all_text):
        if path not in allowed_files:
            fail('unknown_file_in_text')
    allowed_lines = {line for g in facts.get('gaps', []) for line in g['lines']}
    for line in re.findall(r'\b(?:line|ligne)\s+(\d+)\b', all_text, re.I):
        if int(line) not in allowed_lines:
            fail('unknown_line_reference')
    functions = {g['enclosing_function'] for g in facts.get('gaps', []) if g['enclosing_function']}
    for function in re.findall(r'\b(?:fonction|function|méthode|method)\s+`?([A-Za-z_]\w*)\s*\(', all_text):
        if function not in functions:
            fail('unknown_function_reference')
    for key in ('summary', 'pr_risk_summary'):
        if key in value and len(re.findall(r'[.!?](?:\s|$)', value[key])) > 3:
            fail('summary_exceeds_three_sentences')
    return errors


def template(idea, facts):
    if idea == '4.09':
        return {'status': 'ok' if 'total_s' in facts else 'needs_data',
                'summary': f"Durée calculée : {facts['total_s']} secondes. Référence DAG-001." if 'total_s' in facts else 'Données de durée manquantes.',
                'bottlenecks': [{'job_id': job, 'why': 'Appartient au chemin critique calculé.', 'evidence_ids': ['JOB-' + job]}
                                for job in facts.get('critical_path', [])],
                'recommendations': [], 'caveats': ['Faible nombre de mesures pour ' + job + '; référence JOB-' + job + '.'
                                                  for job in facts.get('low_confidence_jobs', [])]}
    status = facts.get('status', 'needs_data')
    return {'status': 'needs_data' if status == 'needs_data' else 'ok',
            'evidence_ids': facts.get('evidence_ids', []) or ['COV-001'],
            'pr_risk_summary': {'covered': 'Aucun écart sur les lignes exécutables mesurées. Référence COV-001.',
                               'coverage_gaps': 'Des lignes modifiées ne sont pas couvertes. Référence COV-001.'}.get(status, 'Données de couverture insuffisantes.'),
            'untested_behaviors': [{'gap_id': g['gap_id'], 'behavior': 'Bloc non exécuté selon le rapport ; comportement à examiner.',
                                   'risk': 'medium', 'evidence_ids': [g['gap_id']]} for g in facts.get('gaps', [])],
            'test_suggestions': [], 'caveats': []}


def failure(status, message, facts=None):
    return {'status': status, 'message': message, 'facts': facts or {}, 'analysis': {'status': 'needs_data'},
            'validation': {'source': 'template_fallback', 'schema_ok': False, 'references_ok': False, 'attempts': 0},
            'evidence_ids': (facts or {}).get('evidence_ids', [])}


def finish(idea, facts, *, client=None, out='artifacts/runs', use_llm=True):
    data = quotable(facts)
    if use_llm and client is None:
        try:
            client = AppLLMClient(idea)
        except Exception:
            # Missing application dependencies cannot block deterministic facts.
            use_llm = False
            data['llm_unavailable'] = True
    client = client or FakeLLMClient([], model='template-only')
    try:
        result = explain(data, schema_for(idea), client, lambda f: template(idea, f),
                         validators=(lambda v, f: domain_errors(idea, v, f),), out=out, use_llm=use_llm)
        result['status'] = facts.get('status', 'ok')
        # Public contract uses source=llm; detailed audit keeps llm_validated.
        if result['validation']['source'] == 'llm_validated':
            result['validation']['source'] = 'llm'
        return result
    except Exception:
        return failure('error', 'Explanation validation or audit failed; no unchecked explanation returned.', data)
