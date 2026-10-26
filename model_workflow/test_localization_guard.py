import json
import unittest
from pathlib import Path

from model_workflow.localization_guard import guard_localization_response


ROOT = Path(__file__).resolve().parents[1]
VALIDATION = ROOT / "training_kaggle/datasets/localization-weak-patch-v3/validation.jsonl"


def first_request():
    row = json.loads(VALIDATION.read_text(encoding="utf-8").splitlines()[0])
    return json.loads(row["messages"][1]["content"])


def candidate_response(request, evidence_ids=None, files=None):
    candidate = request["tool_outputs"]["candidates"][0]
    return json.dumps({
        "task": "fault_localization", "status": "candidate",
        "ranked_files": files if files is not None else [candidate["file"]],
        "evidence_ids": evidence_ids if evidence_ids is not None else [candidate["evidence_id"]],
        "explanation": "Candidate appuyé par l’extrait cité.", "confidence": None,
        "authorizes_execution": False,
    })


class LocalizationGuardTests(unittest.TestCase):
    def test_accepts_candidate_with_linked_evidence(self):
        request = first_request()
        result = guard_localization_response(candidate_response(request), request)
        self.assertTrue(result["accepted"])
        self.assertEqual(result["response"]["status"], "candidate")

    def test_rejects_candidate_without_evidence_and_abstains(self):
        request = first_request()
        result = guard_localization_response(candidate_response(request, []), request)
        self.assertFalse(result["accepted"])
        self.assertEqual(result["response"]["status"], "insufficient_evidence")
        self.assertEqual(result["response"]["ranked_files"], [])
        self.assertEqual(result["response"]["evidence_ids"], [])

    def test_rejects_trace_only_citation_for_candidate(self):
        request = first_request()
        trace_id = next(item["id"] for item in request["evidence"] if item.get("source") == "local_reproduction")
        result = guard_localization_response(candidate_response(request, [trace_id]), request)
        self.assertFalse(result["accepted"])
        self.assertTrue(any(error.startswith("candidate_evidence_not_cited:") for error in result["errors"]))

    def test_rejects_unknown_file_and_malformed_json(self):
        request = first_request()
        unknown = candidate_response(request, files=["src/not-a-candidate.java"])
        self.assertFalse(guard_localization_response(unknown, request)["accepted"])
        malformed = guard_localization_response("{bad json", request)
        self.assertFalse(malformed["accepted"])
        self.assertFalse(malformed["response"]["authorizes_execution"])

    def test_accepts_explicit_abstention(self):
        request = first_request()
        abstention = json.dumps({
            "task": "fault_localization", "status": "insufficient_evidence",
            "ranked_files": [], "evidence_ids": [], "explanation": "Evidence insuffisante.",
            "confidence": None, "authorizes_execution": False,
        })
        result = guard_localization_response(abstention, request)
        self.assertTrue(result["accepted"])
        self.assertEqual(result["response"]["status"], "insufficient_evidence")


if __name__ == "__main__":
    unittest.main()
