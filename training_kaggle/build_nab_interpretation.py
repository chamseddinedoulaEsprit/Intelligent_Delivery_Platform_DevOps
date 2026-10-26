"""Real NAB series -> faithful explanations of existing 4.03 tool outputs.

No synthetic measurements, no use of NAB anomaly labels, no causal labels.
Splits separate metric families, not fictional repositories. This is a domain
transfer pilot, not an independent CI incident benchmark.
"""
import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import requests

from delivery_agents.operations import compute
from training_kaggle.build_tool_corpus import SYSTEM
from training_kaggle.nab_corpus_contract import REVISION, ASSIGNMENT, digest, result
from training_kaggle.profile_campaign import admit


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')


def acquire(relative, root):
    url = f'https://raw.githubusercontent.com/numenta/NAB/{REVISION}/{relative}'
    with requests.get(url, stream=True, timeout=90) as response:
        response.raise_for_status()
        body = bytearray()
        for block in response.iter_content(65536):
            body.extend(block)
            if len(body) > 8_000_000:
                raise ValueError('Source exceeds 8 MB bound')
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return {'path': relative, 'url': url, 'sha256': digest(path), 'bytes': len(body)}


def build(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    protocol = {'created_at': datetime.now(timezone.utc).isoformat(), 'revision': REVISION,
        'assignment': ASSIGNMENT, 'selection': 'Lexicographic first 4 train / 2 validation / 2 test CSV files by category, before values or labels.',
        'window': '24 past observations plus current; nonoverlapping 25-row windows; first 32 train / 16 validation / 16 test windows per series.',
        'threshold': 'Existing 4.03 tool, minimum_delta=0, threshold=3*1.4826*MAD, no fitting.',
        'targets': 'Actual tool outputs; not NAB official labels or human-approved explanations.',
        'training': 'Pinned Qwen base NF4, rank 8, alpha 16, lr 1e-4, 2 epochs, seed 42, smoke 2 steps.',
        'evaluation': 'One paired greedy base/adapter evaluation on held-out metric families; no automatic promotion.',
        'exclusions': 'Invalid numeric/timestamp source rows fail construction; no output-dependent selection.',
        'source_time': 'Dataset timestamps are observation order; ingestion time is not provided. No historical as-of availability claim.'}
    write(out / 'PROTOCOL.json', protocol)
    upstream = out / 'upstream'
    files = [acquire(n, upstream) for n in ('LICENSE.txt', 'data/README.md')]
    if 'Permission is hereby granted' not in (upstream / 'LICENSE.txt').read_text():
        raise ValueError('License text missing')
    tree = requests.get(f'https://api.github.com/repos/numenta/NAB/git/trees/{REVISION}?recursive=1', timeout=60)
    tree.raise_for_status()
    if tree.json().get('truncated'):
        raise ValueError('Incomplete upstream tree')
    names = [x['path'] for x in tree.json()['tree'] if x['type'] == 'blob']
    partitions = {s: [] for s in ASSIGNMENT.values()}
    selected = {}
    for category, split in ASSIGNMENT.items():
        count, windows = (4, 32) if split == 'train' else (2, 16)
        selected[category] = sorted(n for n in names if n.startswith('data/' + category + '/') and n.endswith('.csv'))[:count]
        if len(selected[category]) != count:
            raise ValueError('Not enough source series')
        write(out / 'selected-files-before-values.json', selected)
        for name in selected[category]:
            files.append(acquire(name, upstream))
            path = upstream / name
            with path.open(encoding='utf-8', newline='') as stream:
                records = list(csv.DictReader(stream))
            for index in list(range(24, len(records), 25))[:windows]:
                history = records[index-24:index]
                observation = records[index]
                values = [float(r['value']) for r in history]
                value = float(observation['value'])
                measured = result(values, value)
                # Verify this standalone replay agrees with the unmodified tool.
                replay = compute('4.03', {'decision_at': observation['timestamp'].replace(' ', 'T') + 'Z',
                    'context': name, 'history': [{'value': float(r['value']), 'context': name,
                        'available_at': r['timestamp'].replace(' ', 'T') + 'Z'} for r in history],
                    'observed_value': value, 'minimum_delta': 0})
                if measured != replay:
                    raise ValueError('Replay differs from existing specialist')
                source_sha = digest(path)
                eid = 'E' + hashlib.sha256((source_sha + ':' + str(index)).encode()).hexdigest()[:16]
                context = {'task': '4.03', 'evidence_id': eid, 'computed': measured,
                    'source': 'real_numeric_metric_tool_output',
                    'objective': 'Expliquer un écart statistique déjà calculé, sans annoncer une panne ni une cause.'}
                answer = {'task': '4.03', 'decision': measured['decision'], 'evidence_ids': [eid],
                    'explanation': 'Le calcul retourne ' + measured['decision'] + '. Il compare la mesure à la médiane et à la dispersion des observations antérieures ; il ne prédit pas une panne.',
                    'next_check': 'Vérifier le contexte, la saisonnalité et la persistance du signal avec un opérateur.',
                    'authorizes_execution': False}
                instant = datetime.now(timezone.utc).isoformat()
                row = {'sample_id': source_sha[:16] + ':' + str(index), 'family_id': name,
                    'repository_id': 'numenta/NAB', 'partition_group_id': category,
                    'source_dataset': 'NAB', 'source_artifact': 'upstream/' + name,
                    'source_revision': REVISION, 'source_sha256': source_sha, 'observation_index': index,
                    'license_spdx': 'MIT', 'synthetic': False, 'training_approved': False,
                    'annotation_provenance': 'replayed_specialist_on_real_observations',
                    'explanation_provenance': 'template_not_human_annotation',
                    'task': '4.03', 'idea_id': '4.03', 'split': split,
                    'decision_at': instant, 'available_at': instant,
                    'availability_semantics': 'Acquired snapshot; timestamps in source establish sequence only.',
                    'messages': [{'role': 'system', 'content': SYSTEM},
                        {'role': 'user', 'content': json.dumps(context, ensure_ascii=False)},
                        {'role': 'assistant', 'content': json.dumps(answer, ensure_ascii=False)}]}
                partitions[split].append(row)
    for split, rows in partitions.items():
        (out / (split + '.jsonl')).write_text(''.join(json.dumps(r, ensure_ascii=False, allow_nan=False) + '\n' for r in rows), encoding='utf-8')
    admit(out, '4.03', benchmark='nab_observed_tool')
    manifest = {'source': 'https://github.com/numenta/NAB', 'revision': REVISION, 'files': files,
        'license_spdx': 'MIT', 'attribution': 'Copyright 2014-2024 Numenta Inc.; upstream LICENSE.txt preserved.',
        'rows': {s: len(r) for s, r in partitions.items()}, 'split_unit': 'metric_family',
        'protocol_sha256': digest(out / 'PROTOCOL.json'), 'expert_validated': False,
        'limitations': ['Tool-output interpretation, not learned anomaly detection.',
            'Cloud, advertising and traffic metrics are not labeled CI incidents; domain transfer unvalidated.',
            'No official NAB anomaly labels used, no NAB benchmark score claimed.',
            'Adjacent observations within series correlated; aggregate counts do not establish business efficacy.',
            'Missing-evidence abstention is not evaluated; explanation semantics not human reviewed.',
            'Possible pretraining contamination. No automatic deployment.']}
    write(out / 'corpus_manifest.json', manifest)
    write(out / 'SHA256.json', {p.relative_to(out).as_posix(): digest(p) for p in out.rglob('*') if p.is_file()})
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    print(json.dumps(build(parser.parse_args().out)['rows']))
