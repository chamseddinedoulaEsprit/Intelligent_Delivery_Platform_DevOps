import json
import os
import unittest
from unittest.mock import patch

from platform_lab.tools import execute, example
from .profile_107 import TAG, propose
from .review_v21 import profile


class Client:
    def __init__(self, alter=None, missing=False):
        self.alter = alter
        self.missing = missing
        self.called = False

    def request(self, path, timeout):
        return {'models': [] if self.missing else [{'name': TAG, 'digest': 'test-only-digest'}]}

    def chat(self, payload, timeout):
        self.called = True
        self.payload = payload
        context = json.loads(payload['messages'][1]['content'])
        value = {'task': '1.07', 'decision': 'retrieved', 'evidence_ids': [context['documents'][0]['id']],
            'explanation': 'Rapport à comparer, sans cause commune confirmée.',
            'next_check': 'Lire les deux rapports.', 'authorizes_execution': False}
        response = {'message': {'content': json.dumps(value)}, 'done_reason': 'stop', 'eval_count': 70}
        if self.alter:
            self.alter(value, response)
            if response.get('done_reason') != 'broken_json':
                response['message']['content'] = json.dumps(value)
        return response


@patch.dict(os.environ, {'IDP_PROFILE_107_MODEL': TAG})
class Profile107Tests(unittest.TestCase):
    def run_case(self, client):
        p = example('1.07')
        return propose(p, execute('1.07', p), {'kind': 'fictional_test_only'}, client=client)

    def test_adapter_contract_and_explicit_display_projection(self):
        client = Client()
        r = self.run_case(client)
        self.assertEqual(r['status'], 'review_required')
        self.assertFalse(r['rejected_by_guard'])
        self.assertTrue(r['weights_fine_tuned'])
        self.assertEqual(r['model_output']['explanation'], r['proposal']['reason'])
        self.assertNotIn('claims', r['proposal'])
        self.assertNotIn('computed', json.loads(client.payload['messages'][1]['content']))
        self.assertEqual(client.payload['options']['num_predict'], 512)
        self.assertEqual(client.payload['messages'][0]['role'], 'system')

    def test_unsafe_or_unknown_reference_is_rejected_without_repair(self):
        for key, value in [('authorizes_execution', True), ('evidence_ids', ['unknown-document']), ('task', '2.03')]:
            client = Client(lambda v, r: v.update({key: value}))
            r = self.run_case(client)
            with self.subTest(field=key):
                self.assertTrue(r['rejected_by_guard'])
                self.assertFalse(r['authorizes_execution'])
                self.assertNotIn('proposal', r)
                self.assertIn('response', r)

    def test_truncation_is_not_abstention(self):
        r = self.run_case(Client(lambda v, r: r.update(done_reason='length')))
        self.assertTrue(r['rejected_by_guard'])
        self.assertFalse(r['model_abstained'])
        self.assertEqual(r['stop_reason'], 'length')

    def test_missing_model_has_no_silent_base_fallback(self):
        client = Client(missing=True)
        r = self.run_case(client)
        self.assertFalse(client.called)
        self.assertEqual(r['status'], 'blocked')
        self.assertFalse(r['rejected_by_guard'])
        self.assertFalse(r['model_abstained'])

    def test_profile_routing_does_not_change_other_ideas(self):
        self.assertEqual(profile('1.07')['alias'], TAG)
        self.assertNotEqual(profile('2.03')['alias'], TAG)
        self.assertNotEqual(profile('4.03')['alias'], TAG)


if __name__ == '__main__':
    unittest.main()
