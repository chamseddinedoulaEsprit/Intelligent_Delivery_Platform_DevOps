"""Fabricated UNIT fixtures only, not evaluation or training observations."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from analysis_framework import Analyzer, FakeLLMClient, FrameworkOllamaClient, NeedsData, Registry, analyze
from analysis_framework.numbers import validate_quantities
from explainer_core.llm_client import TransportError
from explainer_core.pipeline import canonical

SCHEMA = {'type': 'object', 'additionalProperties': False,
          'properties': {'summary': {'type': 'string'},
                         'evidence_ids': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1}},
          'required': ['summary', 'evidence_ids']}
FACTS = {'duration_s': 120, 'covered_pct': 33.3333, 'evidence_ids': ['E-001']}
GOOD = {'summary': 'Durée fournie : 2 minutes.', 'evidence_ids': ['E-001']}


class FixtureAnalyzer(Analyzer):
    identifier = 'fixture'
    schema = SCHEMA

    def collect(self, inputs):
        if 'observations' not in inputs:
            raise NeedsData('observations_missing')
        return inputs['observations']

    def compute_facts(self, raw):
        return raw

    def build_prompt(self, facts):
        return 'Domain fixture instructions', canonical({'facts': facts})

    def template(self, facts):
        return {'summary': 'Explication déterministe des observations fournies.',
                'evidence_ids': facts['evidence_ids']}


class FrameworkTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.registry = Registry()
        self.registry.register(FixtureAnalyzer())
        for target in ('urllib.request.urlopen', 'requests.sessions.Session.request'):
            blocker = patch(target, side_effect=AssertionError('network forbidden'))
            blocker.start()
            self.addCleanup(blocker.stop)

    def run_case(self, responses, **kwargs):
        client = FakeLLMClient(responses, model='fixture-selected-model')
        result = analyze('fixture', {'observations': FACTS}, registry=self.registry,
                         client=client, out=self.directory.name, **kwargs)
        return result, client

    def records(self):
        return [json.loads(p.read_text(encoding='utf-8')) for p in
                sorted(Path(self.directory.name).glob('*/*.json'))]

    def test_valid_and_contract(self):
        result, client = self.run_case([GOOD])
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(result['status_label'], 'prototype')
        self.assertEqual(result['facts'], FACTS)
        self.assertEqual(result['validation']['source'], 'llm')
        self.assertTrue(result['validation']['numbers_ok'])
        self.assertEqual(result['validation']['attempts'], 1)
        self.assertIn('Domain fixture instructions', client.calls[0]['system'])

    def test_invalid_json_then_valid(self):
        result, _ = self.run_case(['not JSON', GOOD])
        self.assertEqual(result['validation']['attempts'], 2)
        self.assertEqual(result['validation']['source'], 'llm')
        errors = [r for r in self.records() if r.get('event') == 'validation']
        self.assertEqual(errors[0]['raw_output'], 'not JSON')
        self.assertEqual(errors[0]['validation']['errors'][0]['type'], 'invalid_json')

    def test_invalid_schema_then_valid(self):
        result, _ = self.run_case([{}, GOOD])
        self.assertEqual(result['validation']['attempts'], 2)
        self.assertTrue(result['validation']['schema_ok'])

    def test_unknown_reference_fallback(self):
        result, client = self.run_case([{**GOOD, 'evidence_ids': ['E-999']}] * 2)
        self.assertEqual(len(client.calls), 2)
        self.assertEqual(result['validation']['source'], 'template_fallback')
        records = [r for r in self.records() if r.get('event') == 'validation']
        self.assertFalse(records[0]['validation']['references_ok'])
        self.assertTrue(records[0]['validation']['numbers_ok'])

    def test_invented_number_fallback(self):
        result, _ = self.run_case([{**GOOD, 'summary': 'Durée : 9 minutes.'}] * 2)
        self.assertEqual(result['validation']['source'], 'template_fallback')
        record = next(r for r in self.records() if r.get('event') == 'validation')
        self.assertFalse(record['validation']['numbers_ok'])
        self.assertTrue(record['validation']['references_ok'])

    def test_transport_retry_separate_from_validation(self):
        result, _ = self.run_case([TransportError('private detail'), 'bad', GOOD])
        self.assertEqual(result['validation']['transport_attempts'], 3)
        self.assertEqual(result['validation']['attempts'], 2)
        self.assertNotIn('private detail', canonical(self.records()))

    def test_transport_exhaustion_fallback_not_another_validation_attempt(self):
        result, client = self.run_case([TransportError('x')] * 2)
        self.assertEqual(len(client.calls), 2)
        self.assertEqual(result['validation']['attempts'], 0)
        self.assertEqual(result['validation']['source'], 'template_fallback')

    def test_rules_without_provider(self):
        result = analyze('fixture', {'observations': FACTS}, registry=self.registry,
                         out=self.directory.name)
        self.assertEqual(result['validation']['source'], 'rules')
        self.assertEqual(result['validation']['attempts'], 0)

    def test_missing_data_and_unregistered_return_contract(self):
        result = analyze('fixture', {}, registry=self.registry, out=self.directory.name)
        self.assertEqual(result['status'], 'needs_data')
        result = analyze('1.04', {}, registry=self.registry, out=self.directory.name)
        self.assertEqual(result['status'], 'error')
        self.assertEqual(result['validation']['source'], 'rules')

    def test_invalid_fallback_fails_closed(self):
        self.registry.get('fixture').template = lambda facts: {**GOOD, 'summary': '999 secondes'}
        result, _ = self.run_case(['bad'] * 2)
        self.assertEqual(result['status'], 'error')
        self.assertNotIn('summary', result['analysis'])

    def test_truncated_valid_json_not_accepted(self):
        class Truncated(FakeLLMClient):
            def complete(self, *args):
                response = super().complete(*args)
                self.last_metadata['done_reason'] = 'length'
                return response
        client = Truncated([GOOD, GOOD])
        result = analyze('fixture', {'observations': FACTS}, registry=self.registry,
                         client=client, out=self.directory.name)
        self.assertEqual(result['validation']['source'], 'template_fallback')
        self.assertTrue(any(e['type'] == 'truncation' for r in self.records()
                            for e in r.get('validation', {}).get('errors', [])))

    def test_audit_hash_model_input_and_output(self):
        self.run_case([GOOD])
        for record in self.records():
            digest = record.pop('sha256')
            self.assertEqual(digest, hashlib.sha256(canonical(record).encode()).hexdigest())
            self.assertEqual(record['model'], 'fixture-selected-model')
        self.assertTrue(any(r.get('event') == 'input' for r in self.records()))

    def test_registry_refuses_overwriting(self):
        with self.assertRaises(ValueError):
            self.registry.register(FixtureAnalyzer())

    def test_domain_validator_runs_on_llm_and_template(self):
        def domain(analysis, facts):
            return [{'type': 'reference', 'reason': 'domain_rejected'}] if analysis == GOOD else []
        self.registry.get('fixture').validators = (domain,)
        result, _ = self.run_case([GOOD, GOOD])
        self.assertEqual(result['validation']['source'], 'template_fallback')

    def test_explicit_missing_observations_never_calls_llm(self):
        client = FakeLLMClient([GOOD])
        result = analyze('fixture', {'observations': {'status': 'needs_data', 'evidence_ids': []}},
                         registry=self.registry, client=client, out=self.directory.name)
        self.assertEqual(result['status'], 'needs_data')
        self.assertEqual(client.calls, [])

    def test_execution_authorization_rejected_even_if_schema_allows_it(self):
        analyzer = self.registry.get('fixture')
        analyzer.schema = {**SCHEMA, 'properties': {**SCHEMA['properties'], 'authorizes_execution': {'type': 'boolean'}}}
        result, _ = self.run_case([{**GOOD, 'authorizes_execution': True}] * 2)
        self.assertEqual(result['validation']['source'], 'template_fallback')
        self.assertTrue(any(e['type'] == 'execution' for r in self.records()
                            for e in r.get('validation', {}).get('errors', [])))

    def test_audit_io_failure_returns_error(self):
        with patch('analysis_framework.pipeline.Audit', side_effect=OSError('private path')):
            result = analyze('fixture', {}, registry=self.registry)
        self.assertEqual(result['status'], 'error')
        self.assertTrue(result['analysis']['audit_failed'])
        self.assertNotIn('private path', str(result))

    def test_ollama_transport_reused_and_frozen_json_temperature(self):
        class Transport:
            def chat(self, payload, timeout):
                self.payload, self.timeout = payload, timeout
                return {'message': {'content': json.dumps(GOOD)}, 'done_reason': 'stop', 'eval_count': 12}
        transport = Transport()
        client = FrameworkOllamaClient('explicit-model', timeout=75, transport=transport)
        self.assertEqual(client.complete('system', 'user', SCHEMA), GOOD)
        self.assertEqual(transport.payload['format'], SCHEMA)
        self.assertEqual(transport.payload['options']['temperature'], 0)
        self.assertEqual(transport.payload['model'], 'explicit-model')
        self.assertEqual(transport.timeout, 75)
        self.assertEqual(client.last_metadata['eval_count'], 12)


class QuantityTests(unittest.TestCase):
    def test_units_rounding_and_ignored_metadata(self):
        value = {'summary': 'Étape 4 : 2 minutes, 120 secondes, 33,3 %. Date 2026-10-13.',
                 'job_id': 'job-999', 'lines': [900, 901], 'quote': 'untrusted 9000'}
        self.assertEqual(validate_quantities(value, FACTS), [])

    def test_no_dimension_confusion(self):
        self.assertTrue(validate_quantities({'summary': '120 %'}, FACTS))
        self.assertTrue(validate_quantities({'summary': '33,3333 secondes'}, FACTS))
        self.assertTrue(validate_quantities({'summary': '34 %'}, FACTS))

    def test_structured_invented_numbers_rejected(self):
        self.assertTrue(validate_quantities({'total_s': 999}, FACTS))
        self.assertEqual(validate_quantities({'total_min': 2}, FACTS), [])

    def test_code_digits_never_authorize_quantitative_claims(self):
        facts = {**FACTS, 'code_excerpt': 'value = 999', 'line': 500}
        self.assertTrue(validate_quantities({'summary': '999 secondes'}, facts))
        self.assertTrue(validate_quantities({'summary': '500 secondes'}, facts))


if __name__ == '__main__':
    unittest.main()
