from pathlib import Path
import hashlib
import json
from explainer_core.pipeline import Audit
from explainer_core.llm_client import FakeLLMClient

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1048576), b''):
            digest.update(chunk)
    return digest.hexdigest()


def result(idea, facts=None, *, status='ok', missing=(), analysis=None):
    facts = facts or {}
    return {'analyzer': idea, 'status': status, 'facts': facts,
            'analysis': analysis or {'missing': list(missing)},
            'validation': {'source': 'rules', 'schema_ok': True, 'references_ok': True,
                           'numbers_ok': True, 'attempts': 0},
            'evidence_ids': facts.get('evidence_ids', []), 'status_label': 'prototype',
            'authorizes_execution': False}


def save(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')


def audit_result(inputs, output, out):
    audit = Audit(out, FakeLLMClient([], model='deterministic-or-classical-no-llm'))
    audit.write({'event': 'seven_prototypes_result', 'input': inputs, 'result': output})
    return output
