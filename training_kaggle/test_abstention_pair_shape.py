import unittest
from training_kaggle.abstention_pair_shape import assert_pair


class PairShapeTests(unittest.TestCase):
    def setUp(self):
        self.base = {"task":"fault_localization", "context":{"failing_tests":["demo.Test::fails"]},
            "tool_outputs":{"candidates":[{"file":"src/demo/A.java","evidence_id":"ev-code-a"}]},
            "evidence":[{"id":"ev-code-a","source":"buggy_source_excerpt","file":"src/demo/A.java","content":"void run() {}"},
                        {"id":"ev-failure-x","source":"local_reproduction_trace","content":"failure text"}]}
        self.other = {"task":"fault_localization", "context":{"failing_tests":["demo.Test::fails"]},
            "tool_outputs":{"candidates":[{"file":"src/demo/A.java","evidence_id":"ev-code-a"}]},
            "evidence":[{"id":"ev-code-a","source":"buggy_source_excerpt","file":"src/demo/A.java","content":"void run() {}"},
                        {"id":"ev-failure-x","source":"local_reproduction_trace","content":"other failure"}]}

    def test_same_structure_and_length_passes(self):
        rendered_a, rendered_b = "system user failure text", "system user other failure"
        result = assert_pair(self.base,self.other,rendered_a,rendered_b,lambda x:x.split())
        self.assertTrue(result["passed"])
        self.assertFalse(result["semantic_indistinguishability_proven"])

    def test_different_evidence_count_fails(self):
        self.other["evidence"].pop()
        with self.assertRaisesRegex(ValueError,"structure"):
            assert_pair(self.base,self.other,"a b c","a b c",lambda x:x.split())

    def test_length_difference_fails(self):
        with self.assertRaisesRegex(ValueError,"length"):
            assert_pair(self.base,self.other,"a b c d e f g h i j k l","a",lambda x:x.split())


if __name__ == "__main__":
    unittest.main()
