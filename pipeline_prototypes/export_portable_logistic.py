"""Export fitted parameters and verify validation parity; no train or test read."""
from pathlib import Path
import pickle
import json
import numpy as np
import pandas as pd
from .common import ROOT, save, sha
from .portable_logistic import probability, DIRECTORY


if __name__ == '__main__':
    source = ROOT / 'artifacts/seven-prototypes-20261013/pipeline-failure-ml-attempt2'
    manifest = json.loads((source / 'manifest.json').read_text(encoding='utf-8'))
    assert sha(source / 'model.pkl') == manifest['files']['model.pkl']
    payload = pickle.loads((source / 'model.pkl').read_bytes())
    calibration = payload['model'].calibrated_classifiers_[0]
    estimator = calibration.estimator
    if hasattr(estimator, 'estimator'): estimator = estimator.estimator
    assert list(estimator.named_steps) == ['impute', 'scale', 'model']
    imputer, scaler, logistic = (estimator.named_steps[k] for k in ('impute', 'scale', 'model'))
    assert np.array_equal(logistic.classes_, [0, 1])
    model = {'features': payload['features'], 'imputer_statistics': imputer.statistics_.tolist(),
             'missing_indicator_features': imputer.indicator_.features_.tolist(),
             'scaler_mean': scaler.mean_.tolist(), 'scaler_scale': scaler.scale_.tolist(),
             'coefficients': logistic.coef_[0].tolist(), 'intercept': float(logistic.intercept_[0]),
             'sigmoid_a': float(calibration.calibrators[0].a_), 'sigmoid_b': float(calibration.calibrators[0].b_),
             'source_model_sha256': sha(source / 'model.pkl'), 'no_training': True}
    validation = pd.read_json(source / 'val.jsonl', lines=True)
    x = validation[payload['features']]
    reference = payload['model'].predict_proba(x)[:, 1]
    predicted = [probability({key: None if pd.isna(value) else value for key, value in row.items()}, model) for row in x.to_dict('records')]
    error = float(np.max(np.abs(np.asarray(predicted) - reference)))
    assert error < 1e-12, error
    DIRECTORY.mkdir(parents=True, exist_ok=False)
    save(DIRECTORY / 'model.json', model)
    save(DIRECTORY / 'manifest.json', {'model_sha256': sha(DIRECTORY / 'model.json'), 'source_model_sha256': model['source_model_sha256'],
                                     'validation_cases': len(x), 'maximum_probability_error': error,
                                     'test_opened': False, 'training_executed': False})
    print(json.dumps({'validation_cases': len(x), 'maximum_probability_error': error, 'test_opened': False}))
