import json
from django.test import SimpleTestCase, override_settings

from supervisor.judge import SCHEMA, judge_explanation
from supervisor.guardrails import check_text


MODELS = {
    'developer': 'idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m',
    'investigation': 'idp-qwen3-code-localization-base:q4_k_m',
    'security': 'idp-qwen3-iac-305:contract-v2-q4_k_m',
    'delivery': 'idp-qwen3-anomaly-403:nab-v1-q4_k_m',
}


class FakeTransport:
    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def chat(self, payload, timeout):
        self.calls.append((payload, timeout))
        return {'message': {'content': json.dumps(self.answer)}}


@override_settings(IDP_BO_MODELS=MODELS, IDP_OLLAMA='http://127.0.0.1:11434')
class JudgeTests(SimpleTestCase):
    def test_strict_schema_and_deterministic_options(self):
        fake = FakeTransport({'verdict': 'FAITHFUL', 'unsupported_claims': [], 'reason': 'Supported.'})
        result = judge_explanation('A test failed.', {'status': 'failed'}, MODELS['developer'], client=fake)
        self.assertEqual(result['verdict'], 'FAITHFUL')
        self.assertEqual(fake.calls[0][0]['format'], SCHEMA)
        self.assertEqual(fake.calls[0][0]['options']['temperature'], 0)
        self.assertEqual(fake.calls[0][0]['options']['seed'], 42)
        self.assertFalse(result['authorizes_execution'])
        for invalid in (
            {'verdict': 'OTHER', 'unsupported_claims': [], 'reason': 'x'},
            {'verdict': 'FAITHFUL', 'unsupported_claims': ['x'] * 4, 'reason': 'x'},
            {'verdict': 'FAITHFUL', 'unsupported_claims': [], 'reason': 'x' * 201},
            {'verdict': 'FAITHFUL', 'unsupported_claims': [], 'reason': 'x', 'execute': True},
        ):
            self.assertEqual(judge_explanation('text', {}, MODELS['developer'], client=FakeTransport(invalid))['verdict'], 'NOT_JUDGED')

    def test_judge_model_is_distinct_from_each_author(self):
        for role, author in MODELS.items():
            fake = FakeTransport({'verdict': 'MINOR_ERROR', 'unsupported_claims': [], 'reason': 'Wording.'})
            result = judge_explanation('text', {}, author, client=fake)
            expected = MODELS['developer'] if role == 'investigation' else MODELS['investigation']
            self.assertEqual(result['judge_model'], expected)
            self.assertNotEqual(fake.calls[0][0]['model'], author)

    def test_unavailable_and_nonlocal_endpoint_are_not_judged(self):
        class Unavailable:
            def chat(self, payload, timeout):
                raise ConnectionError('offline')
        self.assertEqual(judge_explanation('text', {}, MODELS['developer'], client=Unavailable())['verdict'], 'NOT_JUDGED')
        self.assertFalse(judge_explanation('text', {}, MODELS['developer'], client=Unavailable())['authorizes_execution'])
        with override_settings(IDP_OLLAMA='https://example.com:11434'):
            fake = FakeTransport({'verdict': 'FAITHFUL', 'unsupported_claims': [], 'reason': 'x'})
            self.assertEqual(judge_explanation('text', {}, MODELS['developer'], client=fake)['verdict'], 'NOT_JUDGED')
            self.assertEqual(fake.calls, [])

    def test_judge_cannot_override_deterministic_guardrails(self):
        facts = {'count': 1}
        rejected = 'There are 987654 failures.'
        violations_before = check_text(rejected, facts)
        fake = FakeTransport({'verdict': 'FAITHFUL', 'unsupported_claims': [], 'reason': 'Supported.'})
        self.assertEqual(judge_explanation(rejected, facts, MODELS['developer'], client=fake)['verdict'], 'FAITHFUL')
        self.assertEqual(check_text(rejected, facts), violations_before)
        self.assertIn('invented_numbers', violations_before)
