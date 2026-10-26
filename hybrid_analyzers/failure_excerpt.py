"""Only the previously fitted train-only classical model; sealed test untouched."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import pickle
from analysis_framework import NeedsData
from delivery_agents.operations import classify
from training_kaggle.extraction101_eval_common import lines, line_span
from training_kaggle.evaluate_extraction101_baselines import predict_lr
from .common import FactsAnalyzer, obj, array, TEXT, EVIDENCE, reference_error

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'artifacts/finetuning-101-exploratory-step3-4-20261013/baselines/tfidf-lr-frozen.pkl'
MODEL_SHA = '65c295bac7fe993562d6d6f2b8c4088c39bf20b1f10b44eef7a3ec8564fb6056'
FAMILIES = ['dependency', 'configuration', 'infrastructure', 'tests', 'code', 'indeterminate']


@lru_cache(maxsize=1)
def load_model():
    raw = MODEL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MODEL_SHA:
        raise ValueError('untrusted_classical_model')
    model = pickle.loads(raw)  # Trusted local bytes only, never an uploaded pickle.
    train_hash = hashlib.sha256((ROOT / 'data/1_01/train.jsonl').read_bytes()).hexdigest()
    if model['train_sha256'] != train_hash:
        raise ValueError('train_hash_mismatch')
    return model


class FailureExcerptAnalyzer(FactsAnalyzer):
    identifier = '1.01'
    schema = obj({'summary': TEXT, 'family_hypothesis': {'enum': FAMILIES},
                  'excerpt': {'type': 'string'}, 'start_line': {'type': ['integer', 'null']},
                  'end_line': {'type': ['integer', 'null']}, 'evidence_ids': EVIDENCE,
                  'caveats': array(TEXT)})
    instructions = ('Reformule une suggestion de passage, jamais un diagnostic. '
                    'Cite uniquement un passage candidat fourni avec ses lignes et son evidence_id. '
                    'family_hypothesis est une hypothèse non apprise ; indeterminate sans indice. '
                    'Précise suggestion de passage et hypothèse non confirmée dans caveats.')

    def __init__(self):
        self.validators = (self.domain,)

    def collect(self, inputs):
        log = inputs.get('log')
        if not isinstance(log, str) or not log.strip():
            raise NeedsData('nonempty_log_required')
        if len(log) > 12000:
            raise NeedsData('log_exceeds_documented_12000_character_budget')
        top_k = inputs.get('top_k', 3)
        if type(top_k) is not int or not 1 <= top_k <= 5:
            raise ValueError('top_k_1_to_5_required')
        return {'log': log, 'top_k': top_k, 'job_context': inputs.get('job_context'),
                'observed_logs': inputs.get('observed_logs'), 'decision_at': inputs.get('decision_at')}

    def compute_facts(self, raw):
        log, candidates = raw['log'], []
        fallback_reason = None
        try:
            payload = load_model()
            vec, model = payload['vectorizer'], payload['model']
            line_rows = lines(log)
            prob = model.predict_proba(vec.transform([r[2] for r in line_rows]))[:, 1]
            # First candidate exactly preserves the measured baseline's contiguous span.
            first = predict_lr({'input': {'log': log}}, vec, model)
            spans = [first]
            spans += [line_span(log, index + 1, index + 1)
                      for index in sorted(range(len(prob)), key=lambda n: (-prob[n], n))]
            for start, end in spans:
                if any(c['char_start'] == start and c['char_end'] == end for c in candidates):
                    continue
                indices = [i for i, (s, e, _) in enumerate(line_rows) if max(s, start) < min(e, end)]
                if not indices:
                    continue
                eid = f'LOG-{len(candidates) + 1:03d}'
                candidates.append({'evidence_id': eid, 'excerpt': log[start:end],
                                   'start_line': min(indices) + 1, 'end_line': max(indices) + 1,
                                   'char_start': start, 'char_end': end, 'score': float(max(prob[i] for i in indices))})
                if len(candidates) >= raw['top_k']:
                    break
        except (OSError, ValueError, ImportError, KeyError):
            fallback_reason = 'classical_model_unavailable_or_invalid'
        rule = None
        if raw['observed_logs'] and raw['decision_at']:
            rule = classify({'logs': raw['observed_logs'], 'decision_at': raw['decision_at']})
        return {'log': log, 'line_count': len(lines(log)), 'candidates': candidates,
                'job_context': raw['job_context'], 'rule_result': rule, 'model_sha256': MODEL_SHA,
                'fallback_reason': fallback_reason, 'evidence_ids': [c['evidence_id'] for c in candidates] or ['RULE-001'],
                'performance': {'char_f1_val': 0.507, 'char_f1_project_cv': 0.250,
                                'status': 'exploratory', 'display_label': 'suggestion de passage'},
                'status': 'needs_data' if not candidates and rule is None else 'ok'}

    def use_llm(self, facts):
        return bool(facts['candidates'])

    @staticmethod
    def domain(value, facts):
        candidates = facts['candidates']
        errors = []
        if candidates and not any(value['excerpt'] == c['excerpt'] and value['start_line'] == c['start_line']
                                  and value['end_line'] == c['end_line'] and c['evidence_id'] in value['evidence_ids'] for c in candidates):
            errors.append(reference_error('excerpt_lines_not_linked_to_candidate'))
        if value['excerpt'] and value['excerpt'] not in facts['log']:
            errors.append(reference_error('quote_not_in_log'))
        if not any('non confirm' in caveat.lower() for caveat in value['caveats']):
            errors.append(reference_error('hypothesis_warning_missing'))
        return errors

    def template(self, facts):
        candidate = facts['candidates'][0] if facts['candidates'] else None
        return {'summary': 'Suggestion de passage à vérifier humainement.' if candidate else 'Règles disponibles, aucun passage décisif validé.',
                'family_hypothesis': 'indeterminate', 'excerpt': candidate['excerpt'] if candidate else '',
                'start_line': candidate['start_line'] if candidate else None,
                'end_line': candidate['end_line'] if candidate else None,
                'evidence_ids': [candidate['evidence_id']] if candidate else ['RULE-001'],
                'caveats': ['Suggestion de passage uniquement ; famille comme hypothèse non confirmée.',
                            'Performance exploratoire, pas de diagnostic ni de cause établie.']}
