import json
import unittest
from pathlib import Path

from training_kaggle.evaluate_localization_ranking_test_hf import load_inputs, stop_reason


ROOT = Path(__file__).resolve().parents[1]


class FrozenOneShotProtocolTests(unittest.TestCase):
    def test_stop_reason_is_explicit(self):
        self.assertEqual(stop_reason([1, 2, 99], 99, 512), "eos")
        self.assertEqual(stop_reason(list(range(512)), 999, 512), "max_new_tokens")
        self.assertEqual(stop_reason([1, 2], 999, 512), "other_stopping_criteria")

    def test_frozen_test_inputs_have_expected_population_and_no_targets(self):
        path = ROOT / "training_kaggle/datasets/localization-ranking-test-v4/test-inputs.jsonl"
        rows = load_inputs(path)
        self.assertEqual(len(rows), 18)
        self.assertEqual({p: sum(r["incident_id"].startswith(p + "-") for r in rows)
                          for p in ("Compress", "Jsoup", "Time")},
                         {"Compress": 8, "Jsoup": 8, "Time": 2})

    def test_old_validation_is_disjoint_from_frozen_test(self):
        def incidents(path):
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
            return {row["incident_id"] for row in rows}
        old = ROOT / "training_kaggle/datasets/defects4j-validation-evidence-v1/validation-inputs.jsonl"
        new = ROOT / "training_kaggle/datasets/localization-ranking-test-v4/test-inputs.jsonl"
        self.assertEqual(len(incidents(old)), 18)
        self.assertFalse(incidents(old) & incidents(new))


if __name__ == "__main__":
    unittest.main()
