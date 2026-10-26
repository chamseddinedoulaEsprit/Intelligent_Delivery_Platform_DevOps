"""Handmade unit fixtures only; no cohort/model data."""
import json
import unittest
from model_workflow.localization_guard import guard_localization_response
from training_kaggle.audit_abstention_evidence import audit


class HybridContractTests(unittest.TestCase):
    def setUp(self):
        self.request = {"task": "fault_localization", "incident_id": "fictional-unit-fixture",
            "tool_outputs": {"candidates": [{"file": "src/demo/Reader.java", "evidence_id": "ev-code-1"}]},
            "evidence": [{"id": "ev-code-1", "file": "src/demo/Reader.java", "content": "void read() {}"}]}

    def answer(self, status, confidence=None):
        return json.dumps({"task": "fault_localization", "status": status,
            "ranked_files": ["src/demo/Reader.java"] if status == "candidate" else [],
            "evidence_ids": ["ev-code-1"] if status == "candidate" else [],
            "explanation": "Handmade contract test; not a semantic judgment.",
            "confidence": confidence, "authorizes_execution": False})

    def test_null_accepted_for_both_statuses(self):
        for status in ("candidate", "insufficient_evidence"):
            with self.subTest(status=status):
                result = guard_localization_response(self.answer(status), self.request)
                self.assertTrue(result["accepted"], result["errors"])
                self.assertIsNone(result["response"]["confidence"])

    def test_numeric_confidence_remains_rejected(self):
        for status in ("candidate", "insufficient_evidence"):
            self.assertFalse(guard_localization_response(self.answer(status, 0.5), self.request)["accepted"])

    def test_file_naming_evidence_fails_negative_check(self):
        self.assertFalse(audit(self.request)["passed"])

    def test_neutral_item_passes_mechanical_check_only(self):
        self.request["evidence"] = [{"id": "ev-code-1", "content": "Runner unavailable before tests began."}]
        result = audit(self.request)
        self.assertTrue(result["passed"])
        self.assertFalse(result["semantic_indirect_links_proven_absent"])


if __name__ == "__main__":
    unittest.main()
