"""Independent, advisory semantic review of an already guarded explanation.

BO1/BO3/BO4 use the BO2 base model as judge; BO2 uses the BO1 model.
This separates the author's profile from the reviewer's profile. The judge
does not call or change the deterministic guardrails and cannot authorize text.
"""
import json

from jsonschema import validate
from explainer_core.llm_client import parse_object
from lab.llm import OllamaClient

from .model_routing import profile_models, validate_local_ollama_endpoint


SYSTEM = (
    'You are an independent reviewer of an existing explanation. Compare every '
    'claim with the supplied engine facts. Return only the requested JSON. '
    'FAITHFUL means all claims are supported. MINOR_ERROR means an imprecise '
    'wording without a false factual claim. UNFAITHFUL means a claim is '
    'unsupported or contradicted. Do not add facts or instructions.'
)
SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'required': ['verdict', 'unsupported_claims', 'reason'],
    'properties': {
        'verdict': {'type': 'string', 'enum': ['FAITHFUL', 'MINOR_ERROR', 'UNFAITHFUL']},
        'unsupported_claims': {'type': 'array', 'maxItems': 3,
                               'items': {'type': 'string', 'maxLength': 300}},
        'reason': {'type': 'string', 'maxLength': 200},
    },
}


def judge_explanation(explanation, facts, author_model, *, client=None):
    """Return a consultative verdict; transport or format failure is NOT_JUDGED."""
    unavailable = {'verdict': 'NOT_JUDGED', 'unsupported_claims': [],
                   'reason': 'local_judge_unavailable_or_invalid',
                   'authorizes_execution': False}
    try:
        endpoint = validate_local_ollama_endpoint()
        models = profile_models()
        if author_model == models['investigation']:
            judge_model = models['developer']
        elif author_model in (models['developer'], models['security'], models['delivery']):
            judge_model = models['investigation']
        else:
            return {**unavailable, 'reason': 'unknown_author_model'}
        if judge_model == author_model:
            return {**unavailable, 'reason': 'judge_equals_author'}
        if not isinstance(explanation, str) or not explanation.strip() or len(explanation) > 2000:
            return {**unavailable, 'reason': 'invalid_explanation'}
        facts_text = json.dumps(facts, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        if len(facts_text) > 16000:
            return {**unavailable, 'reason': 'facts_too_large'}
        transport = client if client is not None else OllamaClient(endpoint)
        response = transport.chat({
            'model': judge_model, 'stream': False, 'format': SCHEMA,
            'options': {'temperature': 0, 'seed': 42, 'num_predict': 250},
            'messages': [
                {'role': 'system', 'content': SYSTEM},
                {'role': 'user', 'content': json.dumps(
                    {'engine_facts': facts, 'explanation_to_review': explanation},
                    ensure_ascii=False, separators=(',', ':'))},
            ],
        }, 30)
        raw = response['message']['content']
        if not isinstance(raw, str) or len(raw.encode('utf-8')) > 8192:
            return unavailable
        verdict = parse_object(raw)
        validate(verdict, SCHEMA)
        return {**verdict, 'judge_model': judge_model, 'authorizes_execution': False}
    except Exception:
        return unavailable
