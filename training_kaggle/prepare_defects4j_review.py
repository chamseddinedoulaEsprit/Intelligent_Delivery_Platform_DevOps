"""Freeze project splits and prepare trace evidence for human annotation.

Official patches remain target-side metadata, never diagnostic input.
Recorded triggering traces are not locally reproduced executions.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(source, out):
    source, out = Path(source), Path(out)
    if out.exists():
        raise FileExistsError('Preserve frozen benchmark')
    rows = [json.loads(line) for line in (source/'annotation_queue.jsonl').read_text().splitlines() if line.strip()]
    projects = sorted({r['repository_id'] for r in rows}, key=lambda p: digest(p.encode()))
    assignments = {p: 'test' if i < 3 else 'validation' if i < 6 else 'train' for i, p in enumerate(projects)}
    candidates, hashes = [], {}
    for row in rows:
        evidence, target_files, triggers = [], [], []
        for artifact in row['artifacts']:
            raw = (source/'Defects4J'/artifact).read_bytes()
            hashes[artifact] = digest(raw)
            text = raw.decode('utf-8', errors='replace')
            if '/trigger_tests/' in artifact:
                triggers = re.findall(r'^--- (.+)$', text, flags=re.M)
                evidence.append({'id': 'trace-' + digest(raw)[:16], 'source': 'upstream_recorded_trigger_trace',
                                 'content': text, 'sha256': digest(raw), 'reproduced_locally': False})
            if artifact.endswith('.src.patch'):
                target_files.extend(re.findall(r'^\+\+\+ b/(.+)$', text, flags=re.M))
        # The review packet contains target metadata separately; only input is sent to Qwen.
        candidates.append({**row, 'split': assignments[row['repository_id']],
            'input': {'task': 'fault_localization', 'incident_id': row['sample_id'],
                      'context': {'failing_tests': triggers, 'code_candidates': []},
                      'tool_outputs': {}, 'evidence': evidence},
            'target_metadata': {'patch_touched_files': sorted(set(target_files)),
                'interpretation': 'Changed files are repair locations, not proof of unique causal responsibility'},
            'expected_output': None, 'reviewer': None, 'review_status': 'pending',
            'training_approved': False,
            'blockers': ['Buggy source checkout and candidate selection independent of patch',
                         'Local reproduction or explicit recorded-trace-only protocol',
                         'Grounded response review and project license review']})
    out.mkdir(parents=True)
    (out/'review_packets.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in candidates), encoding='utf-8')
    manifest = {'dataset': 'Defects4J-review-preparation-v1', 'projects': assignments,
        'source_revision': rows[0]['source_revision'], 'source_queue_sha256': digest((source/'annotation_queue.jsonl').read_bytes()),
        'artifact_hashes': hashes, 'split_rows': dict(Counter(r['split'] for r in candidates)),
        'rows_with_trace': sum(bool(r['input']['evidence']) for r in candidates),
        'approved_rows': 0, 'training_executed': False, 'expert_validated': False,
        'split_policy': 'Project-disjoint, frozen before annotation; 3 test, 3 validation, remaining train',
        'limitations': ['First up to eight active bugs per project, not a representative full-dataset sample',
                       'Public benchmarks may already be present in base model pretraining']}
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return {k:v for k,v in manifest.items() if k != 'artifact_hashes'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.out), indent=2))
