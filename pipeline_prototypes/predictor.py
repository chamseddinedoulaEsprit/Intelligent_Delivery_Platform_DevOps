"""Load only configured local model bytes after manifest verification."""
from pathlib import Path
import json
import pickle
import math
import numpy as np
import pandas as pd
from .common import ROOT, result, sha

MODEL_DIR = ROOT / 'artifacts/seven-prototypes-20261013/pipeline-failure-ml-attempt2'


def predict(inputs, model_dir=None):
    directory = Path(model_dir) if model_dir else MODEL_DIR
    manifest = directory / 'manifest.json'; path = directory / 'model.pkl'
    if not manifest.is_file() or not path.is_file():
        return result('1.02', status='needs_data', missing=['verified_temporal_project_split_classifier'])
    info = json.loads(manifest.read_text(encoding='utf-8'))
    if sha(path) != info['files']['model.pkl']:
        raise ValueError('model_checksum_mismatch')
    payload = pickle.loads(path.read_bytes())  # Trusted local output, never request-supplied.
    values = {}
    for name in payload['features']:
        value = inputs.get(name)
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
            raise ValueError('invalid_pre_run_feature:' + name)
        values[name] = np.nan if value is None else value
    if all(np.isnan(value) for value in values.values()):
        return result('1.02', status='needs_data', missing=['pre_run_features'])
    p = float(payload['model'].predict_proba(pd.DataFrame([values]))[0, 1])
    facts = {'failure_probability': p, 'prediction': 'FAILURE' if p >= .5 else 'SUCCESS',
             'risk_level': 'LOW' if p < .3 else 'MEDIUM' if p < .7 else 'HIGH',
             'model': payload['metadata']['selected_model'], 'model_sha256': sha(path),
             'missing_features_imputed': [key for key, value in values.items() if np.isnan(value)],
             'evidence_ids': ['MODEL-102'], 'main_factors': [],
             'calibration': payload['metadata']['probability_calibration'],
             'limitations': ['Probability is dataset-calibrated, not validated on this application.',
                             'risk thresholds are product policy, not measured risk grades.',
                             'No per-request SHAP factor is invented when SHAP is unavailable.']}
    return result('1.02', facts)
