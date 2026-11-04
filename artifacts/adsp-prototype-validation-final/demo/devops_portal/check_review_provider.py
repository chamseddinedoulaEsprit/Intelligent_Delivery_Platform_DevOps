"""Measure which Gemini models answer a short audit fast enough (synthetic text only; key never printed).

Usage (PowerShell, GEMINI_API_KEY set in the same terminal):
    python -B check_review_provider.py
Then choose the fastest model that answers 200 and set:  $env:IDP_REVIEW_MODEL = '<model>'
"""
import json
import os
import re
import sys
import time

import requests

BASE = 'https://generativelanguage.googleapis.com/v1beta/openai'
NOT_TEXT = ('tts', 'image', 'audio', 'live', 'embed', 'vision', 'native', 'robotics', 'computer')
SAMPLE = {'computed_result': {'facts': {'log': 'AssertionError: -1 != 5'}},
          'explanation_untrusted': 'Le test add échoue : 2 + 3 donne -1 au lieu de 5. Revue humaine requise.'}
SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['verdict', 'issues', 'corrected_explanation'],
          'properties': {'verdict': {'type': 'string', 'enum': ['FAITHFUL', 'MINOR_ISSUES', 'UNFAITHFUL']},
                         'issues': {'type': 'array', 'items': {'type': 'string'}},
                         'corrected_explanation': {'type': ['string', 'null']}}}


def main():
    key = os.environ.get('GEMINI_API_KEY', '')
    if not key:
        sys.exit('GEMINI_API_KEY absente dans ce terminal (saisissez-la de façon masquée).')
    headers = {'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'}
    listing = requests.get(BASE + '/models', headers=headers, timeout=20)
    if listing.status_code != 200:
        sys.exit(f'Liste des modèles refusée : HTTP {listing.status_code}')
    ids = [str(m.get('id', '')).removeprefix('models/') for m in listing.json().get('data', [])]
    flash = [i for i in ids if 'flash' in i and re.fullmatch(r'[\w.\-]{1,80}', i) and not any(x in i for x in NOT_TEXT)]
    print(f'{len(flash)} modèles Flash texte trouvés. Test de chacun (90 s maximum par modèle)…\n')
    for name in sorted(flash, key=lambda i: ('lite' not in i, i))[:8]:
        body = {'model': name, 'reasoning_effort': 'low',
                'messages': [{'role': 'system', 'content': 'Audit this explanation against computed_result. JSON only.'},
                             {'role': 'user', 'content': json.dumps(SAMPLE, ensure_ascii=False)}],
                'response_format': {'type': 'json_schema',
                                    'json_schema': {'name': 'r', 'strict': True, 'schema': SCHEMA}}}
        started = time.monotonic()
        try:
            r = requests.post(BASE + '/chat/completions', headers=headers, json=body, timeout=90)
            status = r.status_code
            verdict = json.loads(r.json()['choices'][0]['message']['content']).get('verdict') if status == 200 else '-'
        except requests.Timeout:
            status, verdict = 'délai', '-'
        except Exception as exc:
            status, verdict = type(exc).__name__, '-'
        print(f'{name:40s} réponse {str(status):6s} {time.monotonic() - started:6.1f} s  verdict {verdict}')


if __name__ == '__main__':
    main()
