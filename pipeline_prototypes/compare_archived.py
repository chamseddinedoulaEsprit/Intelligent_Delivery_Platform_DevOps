"""Paired comparison from frozen predictions, with no new model inference."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from .common import save
from .training import bootstrap_projects


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--run', required=True)
    args = parser.parse_args(); root = Path(args.run)
    frame = pd.read_json(root / 'test.jsonl', lines=True)
    predictions = pd.read_json(root / 'test-predictions.jsonl', lines=True)
    assert frame['content_id'].tolist() == predictions['content_id'].tolist()
    report = json.loads((root / 'evaluation.json').read_text(encoding='utf-8'))
    # The original prior is reconstructed only from saved train labels, no fit.
    train = pd.read_json(root / 'train.jsonl', lines=True)
    baseline = frame['previous_failure_rate'].fillna(float(train['label'].mean())).to_numpy()
    result = bootstrap_projects(frame, predictions['failure_probability'].to_numpy(), baseline)
    result['metric'] = 'paired_average_precision_difference_vs_observable_history'
    result['new_model_inference'] = False
    result['point_difference'] = report['test']['pr_auc_ap'] - report['test_previous_observable_rate']['pr_auc_ap']
    save(root / 'paired-vs-history.json', result)
