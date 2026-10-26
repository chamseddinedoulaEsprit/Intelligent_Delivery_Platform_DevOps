import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from explainer_core.llm_client import FakeLLMClient, InvalidJSONError, OllamaLLMClient, TransportError, client_from_env, parse_object
from explainer_core.pipeline import canonical, explain
from explainer_core.validation import validate

SCHEMA = {'type': 'object', 'additionalProperties': False,
          'properties': {'status': {'enum': ['ok', 'needs_data']}, 'summary': {'type': 'string'},
                         'evidence_ids': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1}},
          'required': ['status', 'summary', 'evidence_ids']}
FACTS = {'duration_s': 12.5, 'evidence_ids': ['E-001']}
GOOD = {'status': 'ok', 'summary': 'Durée observée : 12,5 secondes.', 'evidence_ids': ['E-001']}


def template(facts):
    return {'status': 'ok', 'summary': f"Durée fournie : {facts['duration_s']} secondes.", 'evidence_ids': facts['evidence_ids']}


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        # Any accidental real request is a test failure.
        blocker = patch('explainer_core.llm_client.urlopen', side_effect=AssertionError('network forbidden'))
        blocker.start()
        self.addCleanup(blocker.stop)

    def run_case(self, responses, **kwargs):
        client = FakeLLMClient(responses, model='chosen-test-model')
        result = explain(FACTS, SCHEMA, client, template, out=self.tmp.name, **kwargs)
        return result, client

    def records(self):
        return [json.loads(path.read_text(encoding='utf-8')) for path in sorted(Path(self.tmp.name).glob('*/*.json'))]

    def test_valid_first_response_preserves_facts(self):
        result, client = self.run_case([GOOD])
        self.assertEqual(result['facts'], FACTS)
        self.assertEqual(result['validation']['source'], 'llm_validated')
        self.assertEqual(result['validation']['attempts'], 1)
        self.assertEqual(len(client.calls), 1)

    def test_invalid_json_then_valid_without_repair(self):
        result, _ = self.run_case(['```json\n{}\n```', GOOD])
        self.assertEqual(result['validation']['attempts'], 2)
        self.assertEqual(self.records()[0]['validation']['errors'][0]['type'], 'invalid_json')
        self.assertEqual(self.records()[0]['raw_output'], '```json\n{}\n```')

    def test_invalid_schema_then_valid(self):
        self.run_case([{'status': 'ok'}, GOOD])
        self.assertEqual(self.records()[0]['validation']['errors'][0]['type'], 'schema')

    def test_invented_reference_retries_then_fallback(self):
        bad = {**GOOD, 'evidence_ids': ['E-999']}
        result, _ = self.run_case([bad, bad])
        self.assertEqual(result['validation']['source'], 'template_fallback')
        self.assertEqual(self.records()[0]['validation']['errors'][0]['type'], 'reference')

    def test_invented_number_retries_then_fallback(self):
        result, _ = self.run_case([{**GOOD, 'summary': 'Gain de 99 %.'}] * 2)
        self.assertEqual(result['validation']['source'], 'template_fallback')
        self.assertEqual(self.records()[0]['validation']['errors'][0]['type'], 'number')

    def test_transport_recovery(self):
        result, _ = self.run_case([TransportError('private transport message'), GOOD])
        self.assertEqual(result['validation']['source'], 'llm_validated')
        self.assertEqual(result['validation']['attempts'], 2)
        self.assertNotIn('private transport message', canonical(self.records()))

    def test_transport_exhausted_six_calls_then_fallback(self):
        result, client = self.run_case([TransportError('failure')] * 6)
        self.assertEqual(len(client.calls), 6)
        self.assertEqual(result['validation']['source'], 'template_fallback')
        self.assertEqual(result['validation']['attempts'], 6)

    def test_template_only_no_calls(self):
        result, client = self.run_case([], use_llm=False)
        self.assertEqual(len(client.calls), 0)
        self.assertEqual(result['validation']['source'], 'template_fallback')

    def test_hashes_and_model_in_every_record(self):
        self.run_case([GOOD])
        for record in self.records():
            digest = record.pop('sha256')
            self.assertEqual(digest, hashlib.sha256(canonical(record).encode()).hexdigest())
            self.assertEqual(record['model'], 'chosen-test-model')

    def test_key_never_written_even_if_echoed(self):
        secret = 'unit-test-key-not-a-real-credential'
        client = FakeLLMClient([{**GOOD, 'summary': secret}], api_key=secret)
        explain(FACTS, SCHEMA, client, template, out=self.tmp.name)
        self.assertNotIn(secret, canonical(self.records()))

    def test_missing_jsonschema_fails_before_request(self):
        client = FakeLLMClient([GOOD])
        with patch.dict('sys.modules', {'jsonschema': None}):
            with self.assertRaisesRegex(RuntimeError, 'jsonschema_required'):
                explain(FACTS, SCHEMA, client, template, out=self.tmp.name)
        self.assertFalse(client.calls)

    def test_invalid_template_never_returned(self):
        with self.assertRaisesRegex(ValueError, 'template_fallback_failed_validation'):
            explain(FACTS, SCHEMA, FakeLLMClient([]), lambda _: {**GOOD, 'summary': '99 secondes'},
                    out=self.tmp.name, use_llm=False)

    def test_domain_validator_is_used(self):
        result, _ = self.run_case([GOOD, GOOD], validators=(lambda value, facts: [] if value['summary'].startswith('Durée fournie')
                                      else [{'type': 'reference', 'reason': 'domain_mismatch'}],))
        self.assertEqual(result['validation']['source'], 'template_fallback')

    def test_strict_json_no_duplicate_or_nonfinite(self):
        for raw in ['{"status":"ok","status":"needs_data"}', '{"value":NaN}', '{"value":1e999}', '[]']:
            with self.subTest(raw=raw), self.assertRaises(InvalidJSONError):
                parse_object(raw)

    def test_rounding_and_identifiers(self):
        self.assertTrue(validate(GOOD, SCHEMA, FACTS)['references_ok'])
        self.assertTrue(validate({**GOOD, 'summary': '12.50 secondes'}, SCHEMA, FACTS)['references_ok'])

    def test_ollama_payload_offline(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self): return json.dumps({'message': {'content': json.dumps(GOOD)}, 'done_reason': 'stop'}).encode()
        with patch('explainer_core.llm_client.urlopen', return_value=Response()) as mock:
            client = OllamaLLMClient('selected-model', timeout=17)
            self.assertEqual(client.complete('system', 'user', SCHEMA), GOOD)
            request = mock.call_args.args[0]
            payload = json.loads(request.data)
            self.assertEqual(payload['format'], SCHEMA)
            self.assertEqual(payload['options']['temperature'], 0)
            self.assertFalse(payload['stream'])
            self.assertEqual(mock.call_args.kwargs['timeout'], 17)

    def test_truncated_json_is_rejected_even_when_valid(self):
        class TruncatedFake(FakeLLMClient):
            def complete(self, *args):
                result = super().complete(*args)
                self.last_metadata['done_reason'] = 'length'
                return result
        result = explain(FACTS, SCHEMA, TruncatedFake([GOOD, GOOD]), template, out=self.tmp.name)
        self.assertEqual(result['validation']['source'], 'template_fallback')
        self.assertEqual(self.records()[0]['validation']['errors'][-1]['type'], 'truncation')

    def test_provider_environment_is_explicit(self):
        with patch.dict('os.environ', {'LLM_PROVIDER': 'ollama', 'LLM_MODEL': 'model-two', 'LLM_TIMEOUT_S': '19'}):
            client = client_from_env()
            self.assertEqual(client.model, 'model-two')
            self.assertEqual(client.timeout, 19)
        with patch.dict('os.environ', {'LLM_PROVIDER': 'unsupported'}):
            with self.assertRaises(ValueError): client_from_env()


if __name__ == '__main__':
    unittest.main()
