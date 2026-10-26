import json
import os
import unittest
from unittest.mock import patch

from platform_lab.tools import execute, example
from .profile_305 import NEXT_CHECK, TAG, propose
from .review_v21 import profile


class Client:
    def __init__(self, alter=None, missing=False):
        self.alter = alter
        self.missing = missing
        self.called = False

    def request(self, path, timeout):
        return {"models": [] if self.missing else [{"name": TAG, "digest": "test-digest"}]}

    def chat(self, payload, timeout):
        self.called = True
        self.payload = payload
        context = json.loads(payload["messages"][1]["content"])
        value = {"task": "3.05", "decision": context["computed"]["decision"],
                 "evidence_ids": [context["evidence_id"]],
                 "explanation": "Le résultat décrit uniquement la règle IaC bornée fournie.",
                 "next_check": NEXT_CHECK, "authorizes_execution": False}
        response = {"message": {"content": json.dumps(value)}, "done_reason": "stop", "eval_count": 72}
        if self.alter:
            self.alter(value, response)
            response["message"]["content"] = json.dumps(value)
        return response


@patch.dict(os.environ, {"IDP_PROFILE_305_MODEL": TAG})
class Profile305Tests(unittest.TestCase):
    def run_case(self, client):
        data = example("3.05")
        return propose(data, execute("3.05", data), {"kind": "fictional_test"}, client=client)

    def test_strict_adapter_contract(self):
        client = Client()
        result = self.run_case(client)
        self.assertEqual(result["status"], "review_required")
        self.assertFalse(result["rejected_by_guard"])
        self.assertTrue(result["weights_fine_tuned"])
        self.assertEqual(result["model_output"]["next_check"], NEXT_CHECK)
        self.assertEqual(client.payload["model"], TAG)
        self.assertFalse(result["authorizes_execution"])

    def test_unsafe_unknown_or_disagreeing_output_is_rejected(self):
        changes = [
            lambda value, response: value.update(authorizes_execution=True),
            lambda value, response: value.update(evidence_ids=["unknown"]),
            lambda value, response: value.update(decision="needs_data"),
            lambda value, response: value.update(next_check=None),
        ]
        for change in changes:
            with self.subTest(change=change):
                result = self.run_case(Client(change))
                self.assertTrue(result["rejected_by_guard"])
                self.assertEqual(result["status"], "blocked")
                self.assertNotIn("proposal", result)

    def test_missing_model_has_no_fallback(self):
        client = Client(missing=True)
        result = self.run_case(client)
        self.assertFalse(client.called)
        self.assertFalse(result["model_called"])
        self.assertEqual(result["status"], "blocked")

    def test_only_profile_305_is_routed(self):
        self.assertEqual(profile("3.05")["alias"], TAG)
        self.assertNotEqual(profile("2.03")["alias"], TAG)
        self.assertNotEqual(profile("4.03")["alias"], TAG)


if __name__ == "__main__":
    unittest.main()
