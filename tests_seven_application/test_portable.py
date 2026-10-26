"""Portable arithmetic matches serialized validation model; no test access."""
import json
from pathlib import Path
import unittest
from pipeline_prototypes.portable_logistic import DIRECTORY, probability, predict


class PortableTests(unittest.TestCase):
    def test_export_validation_receipt_and_real_feature_prediction(self):
        manifest = json.loads((DIRECTORY / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['validation_cases'], 8620)
        self.assertLess(manifest['maximum_probability_error'], 1e-12)
        self.assertFalse(manifest['test_opened'])
        row = json.loads(Path('artifacts/seven-prototypes-20261013/pipeline-failure-ml-attempt2/train.jsonl').read_text(encoding='utf-8').splitlines()[0])
        result = predict(row)
        self.assertEqual(result['status'], 'ok')
        self.assertTrue(0 <= result['facts']['failure_probability'] <= 1)
        self.assertFalse(result['authorizes_execution'])

    def test_missing_and_invalid_features(self):
        self.assertEqual(predict({})['status'], 'needs_data')
        with self.assertRaises(ValueError): predict({'files_changed': float('inf')})

    def test_sigmoid_extreme_values_are_finite(self):
        model = {'features': ['x'], 'imputer_statistics': [0], 'missing_indicator_features': [],
                 'scaler_mean': [0], 'scaler_scale': [1], 'coefficients': [1],
                 'intercept': 0, 'sigmoid_a': -1, 'sigmoid_b': 0}
        self.assertEqual(probability({'x': 10000}, model), 1)
