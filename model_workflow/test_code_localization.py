import json
import unittest
from pathlib import Path

from model_workflow.code_localization import (
    LocalizationRequestError, OllamaCodeLocalizer, localize_code,
    validate_code_localization_request,
)


ROOT = Path(__file__).resolve().parents[1]
VALIDATION = ROOT / "training_kaggle/datasets/localization-weak-patch-v3/validation.jsonl"


def request_fixture():
    row = json.loads(VALIDATION.read_text(encoding="utf-8").splitlines()[0])
    return json.loads(row["messages"][1]["content"])


class CodeLocalizationEndpointTests(unittest.TestCase):
    def test_injected_backend_and_guarded_response(self):
        request = request_fixture()
        candidate = request["tool_outputs"]["candidates"][0]
        called = []
        def generate(payload):
            called.append(payload["incident_id"])
            return json.dumps({
                "task": "fault_localization", "status": "candidate",
                "ranked_files": [candidate["file"]],
                "evidence_ids": [candidate["evidence_id"]],
                "explanation": "Piste issue de l’extrait cité.", "confidence": None,
                "authorizes_execution": False,
            })
        result = localize_code(request, generate)
        self.assertEqual(called, [request["incident_id"]])
        self.assertTrue(result["accepted"])
        self.assertFalse(result["authorizes_execution"])

    def test_invalid_model_output_is_fail_closed(self):
        request = request_fixture()
        candidate = request["tool_outputs"]["candidates"][0]
        output = json.dumps({
            "task": "fault_localization", "status": "candidate",
            "ranked_files": [candidate["file"]], "evidence_ids": [],
            "explanation": "Unsupported candidate.", "confidence": None,
            "authorizes_execution": False,
        })
        result = localize_code(request, lambda _: output)
        self.assertFalse(result["accepted"])
        self.assertEqual(result["response"]["status"], "insufficient_evidence")
        self.assertFalse(result["response"]["authorizes_execution"])

    def test_request_rejects_oracle_reference_leak(self):
        request = request_fixture()
        request["weak_target_files"] = ["secret-reference.java"]
        with self.assertRaises(LocalizationRequestError):
            validate_code_localization_request(request)

    def test_request_rejects_candidate_without_evidence_link(self):
        request = request_fixture()
        request["tool_outputs"]["candidates"][0]["evidence_id"] = "missing-id"
        with self.assertRaises(LocalizationRequestError):
            validate_code_localization_request(request)

    def test_ollama_backend_uses_explicit_tag_and_json_contract(self):
        request = request_fixture()
        candidate = request["tool_outputs"]["candidates"][0]
        raw = json.dumps({
            "task": "fault_localization", "status": "candidate",
            "ranked_files": [candidate["file"]], "evidence_ids": [candidate["evidence_id"]],
            "explanation": "Piste liée à la preuve fournie.", "confidence": None,
            "authorizes_execution": False,
        })
        class FakeClient:
            def chat(self, payload, timeout):
                self.payload, self.timeout = payload, timeout
                return {"message": {"content": raw}, "done_reason": "stop"}
        client = FakeClient()
        backend = OllamaCodeLocalizer("qwen3:4b", client=client)
        result = localize_code(request, backend)
        self.assertTrue(result["accepted"])
        self.assertEqual(client.payload["model"], "qwen3:4b")
        self.assertEqual(client.payload["format"], "json")
        self.assertEqual(client.payload["options"]["temperature"], 0)
        self.assertEqual(client.payload["options"]["num_gpu"], -1)

    def test_ollama_truncation_becomes_guarded_abstention(self):
        class TruncatedClient:
            def chat(self, payload, timeout):
                return {"message": {"content": "{\"status\":"}, "done_reason": "length"}
        result = localize_code(request_fixture(), OllamaCodeLocalizer("qwen3:4b", client=TruncatedClient()))
        self.assertFalse(result["accepted"])
        self.assertEqual(result["response"]["status"], "insufficient_evidence")
        self.assertFalse(result["response"]["authorizes_execution"])


if __name__ == "__main__":
    unittest.main()
