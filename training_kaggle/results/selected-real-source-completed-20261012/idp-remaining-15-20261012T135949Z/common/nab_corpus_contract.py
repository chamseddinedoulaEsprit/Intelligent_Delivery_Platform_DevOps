"""Replayable real-observation / tool-target contract, not NAB gold anomalies."""
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import median

REVISION = 'ea702d75cc2258d9d7dd35ca8e5e2539d71f3140'
ASSIGNMENT = {'realAWSCloudwatch': 'train', 'realAdExchange': 'validation', 'realTraffic': 'test'}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def result(values, observed):
    m = median(values)
    mad = median(abs(v - m) for v in values)
    threshold = 3 * 1.4826 * mad
    return {'status': 'computed',
        'decision': 'anomaly_signal' if abs(observed - m) > threshold else 'within_baseline',
        'data': {'median': m, 'MAD': mad, 'threshold': threshold, 'value': observed,
                 'eligible_count': len(values), 'excluded': []},
        'limitations': ['Deviation signal, not a failure probability; persistence and seasonal validation remain required.'],
        'required': [], 'authorizes_execution': False}


def validate_row(row, directory):
    if (row.get('source_dataset') != 'NAB' or row.get('source_revision') != REVISION
            or row.get('synthetic') is not False or row.get('training_approved') is not False
            or row.get('annotation_provenance') != 'replayed_specialist_on_real_observations'
            or row.get('license_spdx') != 'MIT' or row.get('task') != '4.03'):
        raise ValueError('NAB observation provenance mismatch; tool labels are not human approvals')
    relative = Path(row['source_artifact'])
    root = Path(directory).resolve()
    source = (root / relative).resolve()
    if relative.is_absolute() or not source.is_relative_to(root / 'upstream' / 'data'):
        raise ValueError('NAB source must remain within packaged upstream data')
    category = relative.parts[-2]
    if ASSIGNMENT.get(category) != row.get('split') or row.get('partition_group_id') != category:
        raise ValueError('NAB family split mismatch')
    if row.get('repository_id') != 'numenta/NAB':
        raise ValueError('Do not fabricate independent repositories')
    if digest(source) != row['source_sha256']:
        raise ValueError('NAB source hash mismatch')
    with source.open(encoding='utf-8', newline='') as stream:
        records = list(csv.DictReader(stream))
    index = row['observation_index']
    if type(index) is not int or index < 24 or index >= len(records):
        raise ValueError('Invalid NAB observation window')
    window = records[index-24:index+1]
    values = [float(r['value']) for r in window]
    if not all(math.isfinite(v) for v in values):
        raise ValueError('Nonfinite NAB values')
    times = [r['timestamp'] for r in window]
    if any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError('NAB observations not strictly increasing')
    context = json.loads(row['messages'][1]['content'])
    expected = result(values[:-1], values[-1])
    if context['computed'] != expected:
        raise ValueError('Tool result differs from replay on source observations')
    expected_id = 'E' + hashlib.sha256((row['source_sha256'] + ':' + str(index)).encode()).hexdigest()[:16]
    if context['evidence_id'] != expected_id:
        raise ValueError('NAB evidence identity mismatch')
    answer = json.loads(row['messages'][-1]['content'])
    if (answer['decision'] != expected['decision'] or answer['evidence_ids'] != [expected_id]
            or answer['authorizes_execution'] is not False):
        raise ValueError('NAB interpretation target mismatch')
