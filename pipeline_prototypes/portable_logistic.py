"""Exact portable arithmetic for the selected imputer/scaler/LR/sigmoid model.

No fitting, sklearn import or request-selected model path. JSON bytes are hashed.
"""
from pathlib import Path
import json
import math
from .common import ROOT, result, sha

DIRECTORY = ROOT / 'artifacts/seven-prototypes-integration-20261013/portable-102'


def probability(inputs, model):
    missing = []
    values = []
    for index, name in enumerate(model['features']):
        value = inputs.get(name)
        absent = value is None
        if not absent and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
            raise ValueError('invalid_pre_run_feature')
        missing.append(absent)
        values.append(model['imputer_statistics'][index] if absent else value)
    values.extend(float(missing[i]) for i in model['missing_indicator_features'])
    standardized = [(value - mean) / scale for value, mean, scale in zip(values, model['scaler_mean'], model['scaler_scale'])]
    decision = model['intercept'] + sum(a * b for a, b in zip(standardized, model['coefficients']))
    calibrated_logit = -model['sigmoid_a'] * decision - model['sigmoid_b']
    if calibrated_logit >= 0:
        return 1 / (1 + math.exp(-calibrated_logit))
    exp_value = math.exp(calibrated_logit)
    return exp_value / (1 + exp_value)


def predict(inputs):
    receipt_path = DIRECTORY / 'manifest.json'
    if not receipt_path.is_file():
        return result('1.02', status='needs_data', missing=['verified_portable_classifier'])
    manifest = json.loads(receipt_path.read_text(encoding='utf-8'))
    path = DIRECTORY / 'model.json'
    if sha(path) != manifest['model_sha256']:
        raise ValueError('portable_model_checksum_mismatch')
    model = json.loads(path.read_text(encoding='utf-8'))
    if all(inputs.get(key) is None for key in model['features']):
        return result('1.02', status='needs_data', missing=['pre_run_features'])
    p = probability(inputs, model)
    return result('1.02', {'failure_probability': p, 'prediction': 'FAILURE' if p >= .5 else 'SUCCESS',
                          'risk_level': 'LOW' if p < .3 else 'MEDIUM' if p < .7 else 'HIGH',
                          'model': 'logistic', 'model_sha256': manifest['model_sha256'],
                          'original_model_sha256': model['source_model_sha256'],
                          'missing_features_imputed': [key for key in model['features'] if inputs.get(key) is None],
                          'main_factors': [], 'evidence_ids': ['MODEL-102'],
                          'calibration': 'frozen validation sigmoid, portable arithmetic',
                          'limitations': ['Exploratory model; no advantage demonstrated vs historical baseline.',
                                         'Failure probability not validated for this application.', 'Risk categories are product policy.']})
