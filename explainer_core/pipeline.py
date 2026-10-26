"""Two validation attempts; up to two transport retries per attempt."""

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import uuid

from .llm_client import InvalidJSONError, TransportError
from .validation import schema_errors, validate

SYSTEM_PROMPT = "Tu es un assistant d'analyse DevOps. Utilise UNIQUEMENT les faits fournis dans le JSON d'entrée. Ne calcule aucun nombre : cite ceux fournis. Chaque affirmation doit référencer un evidence_id présent dans l'entrée. Si une information manque, réponds avec le statut needs_data. Réponds uniquement avec un JSON conforme au schéma, sans texte autour."


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def redact(value, secret):
    if isinstance(value, dict):
        return {key: '[REDACTED]' if key.lower() in ('api_key', 'authorization', 'token', 'password', 'llm_api_key')
                else redact(child, secret) for key, child in value.items()}
    if isinstance(value, list):
        return [redact(child, secret) for child in value]
    if isinstance(value, str) and secret:
        return value.replace(secret, '[REDACTED]')
    return value


class Audit:
    def __init__(self, root, client):
        self.directory = Path(root) / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex)
        self.directory.mkdir(parents=True, exist_ok=False)
        self.client = client
        self.count = 0

    def write(self, event):
        self.count += 1
        record = redact({'provider': self.client.provider, 'model': self.client.model, **event}, self.client._api_key)
        record['sha256'] = hashlib.sha256(canonical(record).encode('utf-8')).hexdigest()
        path = self.directory / f'{self.count:03d}.json'
        with path.open('x', encoding='utf-8') as handle:
            handle.write(canonical(record) + '\n')


def explain(facts, schema, client, fallback, *, validators=(), out='artifacts/runs', use_llm=True):
    """facts must already be calculated. fallback(facts) returns domain analysis.

    A missing validator dependency or invalid fallback fails closed by raising.
    Clients are per-run; their last-response state is not shared between threads.
    """
    facts = deepcopy(facts)
    canonical(facts)
    schema_errors({}, schema)  # Verify dependency and schema before any request.
    audit = Audit(out, client)
    calls = 0
    validated = None
    analysis = None
    user = canonical({'facts': facts})
    if use_llm:
        for attempt in range(1, 3):
            for transport_try in range(1, 4):
                calls += 1
                client.reset_response()
                try:
                    proposed = client.complete(SYSTEM_PROMPT, user, schema)
                except TransportError:
                    audit.write({'attempt': attempt, 'transport_try': transport_try, 'input': {'system': SYSTEM_PROMPT, 'user': user, 'schema': schema},
                                 'raw_output': client.last_raw, 'validation': {'schema_ok': False, 'references_ok': False,
                                 'errors': [{'type': 'transport', 'reason': 'transport_error'}]}})
                    if transport_try < 3:
                        continue
                    break
                except InvalidJSONError:
                    proposed = None
                if proposed is None:
                    check = {'schema_ok': False, 'references_ok': False, 'errors': [{'type': 'invalid_json', 'reason': 'invalid_json'}]}
                else:
                    check = validate(proposed, schema, facts, validators)
                if client.last_metadata.get('done_reason') == 'length':
                    check['references_ok'] = False
                    check['errors'].append({'type': 'truncation', 'reason': 'generation_limit_reached'})
                audit.write({'attempt': attempt, 'transport_try': transport_try, 'input': {'system': SYSTEM_PROMPT, 'user': user, 'schema': schema},
                             'raw_output': client.last_raw, 'generation': client.last_metadata, 'validation': check})
                if check['schema_ok'] and check['references_ok']:
                    analysis, validated = proposed, check
                break
            if validated is not None:
                break
    source = 'llm_validated' if validated is not None else 'template_fallback'
    if validated is None:
        analysis = fallback(deepcopy(facts))
        validated = validate(analysis, schema, facts, validators)
        if not (validated['schema_ok'] and validated['references_ok']):
            audit.write({'event': 'invalid_template', 'validation': validated, 'raw_output': analysis})
            raise ValueError('template_fallback_failed_validation')
    result = {'facts': facts, 'analysis': analysis,
              'validation': {**validated, 'attempts': calls, 'source': source},
              'evidence_ids': list(facts.get('evidence_ids', []))}
    audit.write({'event': 'final', 'result': result})
    return result
