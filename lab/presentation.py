"""Live diagnostics on archived evidence, saved separately from frozen campaigns."""
import argparse
import json
import sys
import time
import uuid
from pathlib import Path
from .agent import diagnose as deterministic
from .common import BATCH, LAB, RESULTS, read, save, sha, utc
from .evidence_campaign import prewarm
from .evidence_llm import diagnose
from .llm import OllamaClient

SOURCE = LAB / 'results' / 'evidence-20261002' / 'sealed'


def say(message):
    print(f'[{time.strftime("%H:%M:%S")}] {message}', flush=True)


class LiveClient(OllamaClient):
    """Show public tool requests/results without changing policy or payload."""
    def __init__(self, base_url):
        super().__init__(base_url)
        self.seen = set()

    def show_tool(self, name, body):
        key = (name, body)
        if key in self.seen:
            return
        self.seen.add(key)
        data = json.loads(body)
        if 'error' in data:
            say(f'Outil {name} REFUSÉ : {data["error"]}')
        else:
            ids = [o['evidence_id'] for o in data.get('observations', [])]
            say(f'Outil {name} : preuves reçues {", ".join(ids) or "aucune"}')

    def chat(self, payload, timeout):
        for message in payload.get('messages', []):
            if message.get('role') == 'tool':
                self.show_tool(message.get('tool_name', 'invalid'), message['content'])
            prefix = 'Fixed collection dossier, without any policy prediction or expected label: '
            if (message.get('content') or '').startswith(prefix):
                for item in json.loads(message['content'][len(prefix):]):
                    self.show_tool(item['tool'], json.dumps(item['result'], ensure_ascii=False))
        phase = 'finalisation JSON' if 'format' in payload else 'consultation / préchargement'
        say(f'Appel réel à {payload["model"]} : {phase} (en attente)')
        started = time.perf_counter()
        response = super().chat(payload, timeout)
        say(f'Réponse reçue en {time.perf_counter() - started:.1f} s')
        for call in response.get('message', {}).get('tool_calls', []):
            say('Demande du modèle : ' + json.dumps(call.get('function', {}), ensure_ascii=False))
        return response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--case', help='Archived case name; reference never enters the model request')
    parser.add_argument('--mode', choices=['fixed', 'adaptive'], default='fixed')
    args = parser.parse_args()
    refs = read(SOURCE / 'controller' / 'references.json')
    if args.list:
        for case in refs:
            print(f'{case["name"]:32} {case["origin"]}')
        return 0
    if not BATCH or (RESULTS / 'sealed').exists() or (RESULTS / 'comparison').exists():
        parser.error('Set IDP_LAB_BATCH to a new demo batch, not an existing campaign')
    case = next((c for c in refs if c['name'] == args.case), None)
    if case is None:
        parser.error('Choose --case from --list')
    config = read(SOURCE / 'config.json')
    view = SOURCE / 'views' / case['run_id']
    before = {p.name: sha(p) for p in view.iterdir() if p.is_file()}
    folder = RESULTS / 'presentation' / uuid.uuid4().hex
    folder.mkdir(parents=True, exist_ok=False)
    save(folder / 'context.json', dict(started_at=utc(), role='presentation_snapshot_replay',
        source_run_id=case['run_id'], source_view=str(view), source_hashes=before,
        new_docker_validation=False, new_independent_test=False, config=config,
        presentation_sha256=sha(Path(__file__))))
    say(f'Sorties séparées : {folder}')
    say('RELECTURE de preuves archivées ; appels réels, aucun nouveau probe Docker.')
    for policy in ('baseline', 'agent'):
        result = deterministic(view, policy)
        save(folder / f'{policy}.json', result)
        say(f'{policy} : {result["proposed_category"]}, {result["tool_calls"]} outils, {result["duration_seconds"]:.3f} s')
    client = LiveClient(config['base_url'])
    installed = next((m for m in client.request('/api/tags').get('models', []) if m['name'] == config['model']), None)
    if not installed or installed.get('digest') != config['digest']:
        raise RuntimeError('Expected installed model digest unavailable; no download attempted')
    try:
        say('Déchargement puis préchargement du modèle pour limiter le cache.')
        warm = prewarm(client, config['model'], folder / 'warmup.json')
        result = diagnose(view, args.mode, config['model'], client=client,
            budget=config['budget'], timeout=config['timeout'], max_chars=config['max_chars'], options=config['options'])
        result['prewarm_seconds'] = warm['duration_seconds']
        result['diagnostic_plus_prewarm_seconds'] = result['duration_seconds'] + warm['duration_seconds']
        save(folder / f'{args.mode}.json', result)
    finally:
        try:
            save(folder / 'unload.json', client.request('/api/generate', dict(model=config['model'], keep_alive=0, stream=False), timeout=30))
        finally:
            after = {p.name: sha(p) for p in view.iterdir() if p.is_file()}
            save(folder / 'source-integrity.json', dict(unchanged=before == after, before=before, after=after))
            if before != after:
                raise RuntimeError('Archived source changed during demonstration')
    say(f'Catégorie : {result["proposed_category"]} ; validation : {result["status"]}')
    print(json.dumps(result.get('final_response'), indent=2, ensure_ascii=False), flush=True)
    final = result.get('final_response')
    for evidence_id in (final.get('evidence_ids', []) if isinstance(final, dict) else []):
        say(f'Preuve citée {evidence_id} : ' + json.dumps(result['supplied_observations'].get(evidence_id), ensure_ascii=False))
    say(f'Erreurs : {result.get("errors", []) + result.get("validation_errors", [])}')
    say(f'{result["tool_calls"]} appels d’outils, dont {result["invalid_tool_calls"]} refusés ; diagnostic {result["duration_seconds"]:.1f} s ; avec préchargement {result["diagnostic_plus_prewarm_seconds"]:.1f} s')
    # Only score against the controller reference AFTER the diagnostic.
    accepted_correct = result['status'] == 'passed' and result['proposed_category'] == case['expected']
    save(folder / 'comparison-after-diagnostic.json', dict(expected=case['expected'], accepted_correct=accepted_correct,
        human_review='not_performed', role='presentation_regression_only'))
    say(f'Référence révélée après diagnostic : {case["expected"]} ; accepté et correct : {accepted_correct}')
    say('La justification reste à vérifier par un humain.')
    return 0 if accepted_correct else 2


if __name__ == '__main__':
    sys.exit(main())
