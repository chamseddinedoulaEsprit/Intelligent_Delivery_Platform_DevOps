"""Consultative local smoke scenarios, separate from OFFLINE unit tests.

Never opens the 1.01 test partition. Existing outputs are never overwritten.
Transport failures only permit switching to Qwen; invalid content is not a reason
to tune prompts or rerun additional models. Raw audit events are retained.
"""
import argparse
import json
from pathlib import Path
import time
from analysis_framework import FrameworkOllamaClient
from .critical_path import CriticalPathAnalyzer
from .service import analyze


def execute(out):
    root = Path(__file__).resolve().parents[1]
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    artifacts = root / 'artifacts/hybrid-architecture-20261013'
    collected = json.loads((artifacts / 'critical-collected-test.json').read_text(encoding='utf-8'))
    if collected['status'] != 'ok':
        critical = {}
    else:
        critical = {'workflow_yaml': (artifacts / 'pluggy-test.yml').read_text(encoding='utf-8'),
                    'duration_statistics': collected['facts']['statistics'], 'metadata': collected['facts']['metadata']}
    # Deterministic FIRST validation example only; target is not used.
    row = json.loads((root / 'data/1_01/val.jsonl').read_text(encoding='utf-8').splitlines()[0])
    attempts = [{'id': 'synthetic-rerun-' + str(i), 'test_id': 'demo_test',
                 'commit_id': 'synthetic-commit', 'environment_id': 'synthetic-env',
                 'artifact_id': 'synthetic-artifact', 'seed': 42, 'order_id': 'fixed',
                 'available_at': '2026-01-01T00:00:00Z', 'outcome': 'fail' if i == 1 else 'pass',
                 'log': 'connection timeout' if i == 1 else 'test passed'} for i in range(3)]
    scenarios = [('4.09', critical, 'public_pinned_workflow_measured_durations'),
                 ('1.01', {'log': row['input']['log'], 'job_context': row['input'].get('job_context')}, 'LogChunks_validation_first_row'),
                 ('1.04', {'decision_at': '2026-01-02T00:00:00Z', 'test_attempts': attempts, 'synthetic': True}, 'explicitly_synthetic_reruns')]
    results = []
    plan = {'temperature': 0, 'seed': 42, 'num_ctx': 8192, 'num_predict': 512,
            'timeout_s_per_request': 45, 'keep_alive': '5m', 'models': ['llama3.1:8b', 'idp-qwen3-code-localization-base:q4_k_m'],
            'test_opened': False, 'selection_rule': 'Llama first; Qwen only if any Llama transport_error'}
    (out / 'plan.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
    for aid, inputs, provenance in scenarios:
        for model in plan['models']:
            folder = out / (aid.replace('.', '-') + '-' + ('llama' if model.startswith('llama') else 'qwen'))
            client = FrameworkOllamaClient(model, timeout=45, num_ctx=8192, num_predict=512, keep_alive='5m')
            print('Running ' + aid + ' with ' + model, flush=True)
            tick = time.perf_counter()
            result = analyze(aid, inputs, client=client, out=folder)
            elapsed = time.perf_counter() - tick
            records = [json.loads(p.read_text(encoding='utf-8')) for p in folder.glob('*/*.json')]
            errors = sum(r.get('event') == 'transport_error' for r in records)
            record = {'analyzer': aid, 'model': model, 'provenance': provenance,
                      'duration_s': elapsed, 'transport_errors': errors, 'result': result}
            with (out / 'results.jsonl').open('a', encoding='utf-8') as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + '\n')
            results.append(record)
            print(json.dumps({'analyzer': aid, 'model': model, 'duration_s': elapsed,
                              'source': result['validation']['source'], 'transport_errors': errors}), flush=True)
            if model.startswith('llama') and errors == 0:
                break
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', required=True)
    execute(parser.parse_args().out)
