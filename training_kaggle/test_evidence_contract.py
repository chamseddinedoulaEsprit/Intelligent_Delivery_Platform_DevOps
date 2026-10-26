import unittest
from training_kaggle.evidence_contract import validate_response


class EvidenceContractTests(unittest.TestCase):
    def setUp(self):
        self.request = {'task': 'fault_localization', 'tool_outputs': {}, 'evidence': [{'id': 'E1'}]}
        self.answer = {'task': 'fault_localization', 'status': 'candidate',
            'decision': {'component': 'A'}, 'confidence': None, 'evidence_ids': ['E1'],
            'explanation': 'Candidate supported by trace.', 'limitations': 'Not causal proof.',
            'authorizes_execution': False}

    def test_unknown_evidence_and_invented_confidence_rejected(self):
        self.answer.update(confidence=.83, evidence_ids=['E9'])
        result = validate_response(self.request, self.answer)
        self.assertIn('invalid_evidence_reference', result['errors'])
        self.assertIn('confidence_not_from_tool', result['errors'])

    def test_abstention_and_candidate_remain_under_review(self):
        self.assertEqual(validate_response(self.request, self.answer)['status'], 'review_required')
        self.answer.update(status='insufficient_evidence', decision=None,
                           evidence_ids=[], required_evidence=['buggy source'])
        self.assertEqual(validate_response(self.request, self.answer)['status'], 'review_required')

    def test_execution_permission_rejected(self):
        self.answer['authorizes_execution'] = True
        self.assertIn('execution_not_disabled', validate_response(self.request, self.answer)['errors'])
