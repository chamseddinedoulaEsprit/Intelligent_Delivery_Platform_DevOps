"""Observed mixed outcomes, not a learned or confirmed cause."""
from collections import defaultdict
from analysis_framework import NeedsData
from delivery_agents.operations import compute
from delivery_agents.validation import eligible
from .common import FactsAnalyzer, obj, array, TEXT, EVIDENCE, reference_error, strings
import re

CATEGORIES = ['concurrency', 'order', 'network', 'time', 'resources', 'indeterminate']
CONTROL_KEYS = ('test_id', 'commit_id', 'environment_id', 'artifact_id', 'seed', 'order_id')
MIN_RERUNS = 3


class FlakyTestAnalyzer(FactsAnalyzer):
    identifier = '1.04'
    schema = obj({'summary': TEXT, 'hypotheses': array(obj({
        'category': {'enum': CATEGORIES}, 'rationale': TEXT, 'evidence_ids': EVIDENCE,
        'quote': {'type': 'string'}, 'confirmed': {'const': False}})),
        'evidence_ids': EVIDENCE, 'caveats': array(TEXT)})
    instructions = ('Causes POSSIBLES uniquement, hypothèses non confirmées. Cite un extrait EXACT '
                    'du log/code fourni et son evidence_id ; sans indice catégorie indeterminate, quote vide. '
                    'Ne déduis jamais une cause à partir du seul mélange pass/fail. Aucun corpus appris.')

    def __init__(self):
        self.validators = (self.domain,)

    def collect(self, inputs):
        if not inputs.get('decision_at') or not isinstance(inputs.get('test_attempts'), list):
            raise NeedsData('timestamped_reruns_required')
        return inputs

    def compute_facts(self, raw):
        legacy = compute('1.04', raw)
        accepted, excluded = eligible(raw['test_attempts'], raw['decision_at'])
        groups = defaultdict(list)
        for index, row in enumerate(accepted):
            if all(k in row and row[k] is not None for k in CONTROL_KEYS) and row.get('outcome') in ('pass', 'fail'):
                groups[tuple(str(row[k]) for k in CONTROL_KEYS)].append((index, row))
        observations, evidence = [], []
        for keys, rows in sorted(groups.items()):
            if len(rows) < MIN_RERUNS:
                continue
            fails = sum(row['outcome'] == 'fail' for _, row in rows)
            observations.append({'conditions': dict(zip(CONTROL_KEYS, keys)), 'attempts': len(rows),
                                 'failures': fails, 'failure_pct': 100 * fails / len(rows),
                                 'observed_status': 'flaky_observed' if 0 < fails < len(rows) else 'stable_observed'})
            for index, row in rows:
                evidence.append({'evidence_id': f'RUN-{index + 1:03d}', 'outcome': row['outcome'],
                                 'log': row.get('log', ''), 'code': row.get('code', '')})
        return {'status': 'ok' if observations else 'needs_data', 'observed_status': 'flaky_observed'
                if any(o['observed_status'] == 'flaky_observed' for o in observations) else 'stable_observed' if observations else 'needs_data',
                'groups': observations, 'minimum_reruns': MIN_RERUNS, 'legacy_decision': legacy['decision'],
                'evidence': evidence, 'evidence_ids': [e['evidence_id'] for e in evidence],
                'excluded_attempts': excluded, 'synthetic': raw.get('synthetic') is True,
                'limitations': ['Identical supplied controls do not prove all hidden conditions identical.',
                                'stable_observed means no contradiction observed, not guaranteed stability.']}

    @staticmethod
    def domain(value, facts):
        errors = []
        evidence = {e['evidence_id']: e for e in facts['evidence']}
        for hypothesis in value['hypotheses']:
            if hypothesis['category'] != 'indeterminate' and not hypothesis['quote']:
                errors.append(reference_error('hypothesis_requires_observed_quote'))
            if hypothesis['quote'] and not any(hypothesis['quote'] in evidence[e].get('log', '')
                                               or hypothesis['quote'] in evidence[e].get('code', '')
                                               for e in hypothesis['evidence_ids'] if e in evidence):
                errors.append(reference_error('hypothesis_quote_not_in_linked_evidence'))
            if hypothesis['category'] != 'indeterminate' and not re.search(r'possible|hypoth[eè]se|could|may|might', hypothesis['rationale'], re.I):
                errors.append(reference_error('hypothesis_must_be_explicitly_tentative'))
        text = strings(value).lower()
        if re.search(r'(?<!non )(?<!not )\b(?:cause confirmée|confirmed cause|cause certaine|definitely caused|prouve la cause|est la cause|root cause is)\b', text):
            errors.append(reference_error('confirmed_cause_forbidden'))
        if not any('non confirm' in c.lower() for c in value['caveats']):
            errors.append(reference_error('unconfirmed_warning_required'))
        return errors

    def template(self, facts):
        return {'summary': 'Résultats contradictoires observés.' if facts['observed_status'] == 'flaky_observed'
                else 'Aucun résultat contradictoire observé dans les conditions fournies.',
                'hypotheses': [{'category': 'indeterminate', 'rationale': 'Cause indéterminée avec les observations disponibles.',
                                'evidence_ids': facts['evidence_ids'], 'quote': '', 'confirmed': False}],
                'evidence_ids': facts['evidence_ids'],
                'caveats': ['Hypothèses non confirmées ; les reruns ne prouvent pas une cause.']}
