import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from training_kaggle.evaluate_localization_hf_conditions import (
    EXPECTED_ADAPTER_SHA256,
    EXPECTED_VALIDATION_SHA256,
    SYSTEM_A,
    SYSTEM_B,
    build_baselines,
    case_components,
    find_unique_input_roots,
    make_messages,
    make_synthetic_abstention_rows,
    sha256_file,
)


ROOT = Path(__file__).resolve().parents[1]


class HuggingFaceLocalizationEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.corpus = ROOT / "training_kaggle/datasets/localization-weak-patch-v3"
        self.rows = [json.loads(x) for x in (self.corpus / "validation.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]

    def test_frozen_local_artifact_hashes_match_expected(self):
        self.assertEqual(sha256_file(self.corpus / "validation.jsonl"), EXPECTED_VALIDATION_SHA256)
        adapter = ROOT / "training_kaggle/results/localization-weak-patch-v1-completed-v2/adapter"
        for name, expected in EXPECTED_ADAPTER_SHA256.items():
            self.assertEqual(sha256_file(adapter / name), expected)

    def test_model_messages_exclude_assistant_weak_target(self):
        row = self.rows[0]
        request, target = case_components(row)
        messages_a = make_messages(request, "A")
        messages_b = make_messages(request, "B")
        self.assertEqual(len(messages_a), 2)
        self.assertEqual(messages_a[1]["content"], row["messages"][1]["content"])
        self.assertIn("AUTHORIZED CANDIDATE FILES", messages_b[1]["content"])
        self.assertIn("PERMITTED EVIDENCE IDS", messages_b[1]["content"])
        self.assertIn(row["messages"][1]["content"], messages_b[1]["content"])
        for messages in (messages_a, messages_b):
            self.assertNotIn("weak_target_files", messages[1]["content"])
            self.assertNotIn("patch_touched_files", messages[1]["content"])
        self.assertTrue(target)
        self.assertNotEqual(SYSTEM_A, SYSTEM_B)

    def test_synthetic_abstention_rows_are_labeled_outside_model_input(self):
        synthetic = make_synthetic_abstention_rows(self.rows)
        self.assertEqual(len(synthetic), 24)
        self.assertEqual(len({x["parent_incident_id"] for x in synthetic}), 8)
        for item in synthetic:
            self.assertTrue(item["expected_model_abstention"])
            self.assertNotIn("expected_model_abstention", item["request"])
            self.assertNotIn("synthetic_kind", item["request"])
            if item["synthetic_kind"] in ("no_candidates", "no_candidates_or_evidence"):
                self.assertEqual(item["request"]["tool_outputs"]["candidates"], [])
            if item["synthetic_kind"] in ("no_evidence", "no_candidates_or_evidence"):
                self.assertEqual(item["request"]["evidence"], [])

    def test_baselines_rank_only_requests_and_are_deterministic(self):
        pairs = [case_components(row) for row in self.rows]
        one, project_map = build_baselines(self.rows, pairs)
        two, _ = build_baselines(self.rows, pairs)
        self.assertEqual(one, two)
        self.assertEqual(set(one), {"first_candidate", "bm25", "random"})
        self.assertEqual(len(project_map), 8)
        for cases in one.values():
            self.assertEqual(set(cases), {request["incident_id"] for request, _ in pairs})

    def test_input_discovery_requires_exact_validation_and_adapter_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            validation = root / "corpus" / "validation.jsonl"
            adapter = root / "model" / "adapter"
            validation.parent.mkdir(parents=True)
            adapter.mkdir(parents=True)
            validation.write_text("fixture", encoding="utf-8")
            (adapter / "adapter_config.json").write_text(json.dumps({
                "base_model_name_or_path": "Qwen/Qwen3-4B-Instruct-2507"}), encoding="utf-8")
            (adapter / "adapter_model.safetensors").write_bytes(b"weights")
            hashes = {
                "validation.jsonl": EXPECTED_VALIDATION_SHA256,
                "adapter_config.json": EXPECTED_ADAPTER_SHA256["adapter_config.json"],
                "adapter_model.safetensors": EXPECTED_ADAPTER_SHA256["adapter_model.safetensors"],
            }
            with patch("training_kaggle.evaluate_localization_hf_conditions.sha256_file",
                       side_effect=lambda p: hashes[Path(p).name]):
                selected_v, selected_a, _, _ = find_unique_input_roots(root)
            self.assertEqual(selected_v, validation)
            self.assertEqual(selected_a, adapter)


if __name__ == "__main__":
    unittest.main()
