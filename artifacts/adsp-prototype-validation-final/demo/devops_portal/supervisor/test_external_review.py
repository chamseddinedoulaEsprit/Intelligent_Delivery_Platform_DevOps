"""External AI audit: advisory only, corrections re-checked by guardrails, redaction, no real API call."""
import json
import os
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from . import external_review
from .orchestrator import synthesize
from .test_orchestrator import FakeOllama

FAKE_KEY = 'test-gemini-key-' + 'x' * 30   # synthetic, never valid
RESULT = {'facts': {'line': 7, 'log': 'File "test_app.py", line 5\nAssertionError: -1 != 5\n'
                    'contact dev@example.com from C:\\Users\\chams\\repo token=abc123'}}


class FakeResponse:
    def __init__(self, advice, status=200, error='', raw=None):
        self.status_code, self.advice, self.error, self.raw = status, advice, error, raw

    def json(self):
        if self.status_code != 200:
            if self.error.isupper():   # Gemini style: list wrapper, numeric code, textual status
                return [{'error': {'code': self.status_code, 'message': 'upstream text sk-should-not-be-kept',
                                   'status': self.error}}]
            return {'error': {'message': 'secret-looking upstream text sk-should-not-be-kept', 'code': self.error}}
        return {'choices': [{'message': {'content': self.raw if self.raw is not None else json.dumps(self.advice)}}]}


class FakeTransport:
    def __init__(self, advice, status=200, error='', statuses=None):
        self.advice, self.status, self.error, self.calls = advice, status, error, []
        self.statuses = list(statuses or [])

    def __call__(self, url, **kwargs):
        self.calls.append((url, kwargs))
        status = self.statuses.pop(0) if self.statuses else self.status
        return FakeResponse(self.advice, status, self.error if status != 200 else '')


@override_settings(IDP_EXTERNAL_REVIEW=True, IDP_EXTERNAL_REVIEW_PROVIDER='gemini', IDP_EXTERNAL_REVIEW_MODEL='')
@patch.dict(os.environ, {'GEMINI_API_KEY': FAKE_KEY})
class ExternalReviewTests(SimpleTestCase):
    def test_gemini_is_the_default_provider(self):
        transport = FakeTransport({'verdict': 'FAITHFUL', 'issues': [], 'corrected_explanation': None})
        out = external_review.review('1.01', 'q', RESULT, 'La ligne 7 est citée.', transport=transport)
        url, kwargs = transport.calls[0]
        self.assertIn('generativelanguage.googleapis.com', url)
        self.assertEqual(kwargs['headers']['Authorization'], 'Bearer ' + FAKE_KEY)
        self.assertEqual((out['provider'], out['provider_label'], out['model']), ('gemini', 'Gemini', 'gemini-flash-lite-latest'))
        self.assertEqual(kwargs['json']['reasoning_effort'], 'low')

    def test_timeout_is_explained(self):
        import requests

        def slow(url, **kwargs):
            raise requests.ReadTimeout('slow')
        with patch.dict(external_review.PAUSED_UNTIL, {}, clear=True):
            out = external_review.review('1.01', 'q', RESULT, 'x', transport=slow)
            self.assertEqual(out['reason'], 'unavailable_ReadTimeout')
            self.assertIn('délai de réponse dépassé', out['reason_fr'])
            calls = []
            again = external_review.review('2.02', 'q', RESULT, 'x', transport=lambda *a, **k: calls.append(1))
            self.assertEqual((again['reason'], calls), ('paused_after_timeout', []))   # no second 60 s wait

    def test_plain_json_fallback_when_structured_output_is_rejected(self):
        fenced = '```json\n{"verdict": "FAITHFUL", "issues": [], "corrected_explanation": null}\n```'
        transport = FakeTransport({}, statuses=[400, 200])
        transport.raw = fenced
        original = FakeResponse.__init__
        with patch.object(FakeResponse, '__init__', lambda s, a, st=200, e='', raw=None: original(s, a, st, e, fenced)):
            out = external_review.review('1.01', 'q', RESULT, 'La ligne 7 est citée.', transport=transport)
        self.assertEqual((out['verdict'], len(transport.calls)), ('FAITHFUL', 2))
        self.assertNotIn('response_format', transport.calls[1][1]['json'])

    @patch('supervisor.external_review.RETRY_AFTER_S', 0)
    def test_gemini_free_tier_limit_is_explained(self):
        limited = FakeTransport({}, status=429, error='RESOURCE_EXHAUSTED')
        out = external_review.review('1.01', 'q', RESULT, 'x', transport=limited)
        self.assertEqual(out['reason'], 'http_429:resource_exhausted')
        self.assertIn('limite gratuite', out['reason_fr'])
        self.assertEqual(len(limited.calls), 2)                        # a per-minute limit is retried once

    def test_unknown_default_model_is_replaced_by_a_discovered_one(self):
        class Listing:
            status_code = 200
            def json(self):
                return {'data': [{'id': 'models/gemini-2.0-flash'}, {'id': 'models/gemini-3.0-flash'},
                                 {'id': 'models/gemini-3.0-flash-lite'}, {'id': 'models/gemini-3.0-flash-image'},
                                 {'id': 'models/text-embedding-004'}, {'id': 'models/gemini-3.5-flash-preview'}]}
        advice = {'verdict': 'FAITHFUL', 'issues': [], 'corrected_explanation': None}
        transport = FakeTransport(advice, error='NOT_FOUND', statuses=[404, 200])
        listed = []
        with patch.dict(external_review.DISCOVERED, {}, clear=True):
            out = external_review.review('1.01', 'q', RESULT, 'La ligne 7 est citée.', transport=transport,
                                         lister=lambda url, **kw: listed.append(url) or Listing())
            remembered = dict(external_review.DISCOVERED)
        self.assertTrue(listed[0].endswith('/openai/models'))
        self.assertEqual(out['verdict'], 'FAITHFUL')
        self.assertEqual(out['model'], 'gemini-3.0-flash-lite')       # fast stable text model preferred
        self.assertEqual(transport.calls[1][1]['json']['model'], 'gemini-3.0-flash-lite')
        self.assertEqual(remembered, {'gemini': 'gemini-3.0-flash-lite'})

    def test_mistyped_model_falls_back_to_a_discovered_one(self):
        class Listing:
            status_code = 200
            def json(self):
                return {'data': [{'id': 'models/gemini-3.5-flash'}, {'id': 'models/gemini-3.5-flash-lite'}]}
        advice = {'verdict': 'FAITHFUL', 'issues': [], 'corrected_explanation': None}
        transport = FakeTransport(advice, error='NOT_FOUND', statuses=[404, 200])
        with patch.dict(external_review.DISCOVERED, {}, clear=True), \
             patch.dict(os.environ, {'IDP_REVIEW_MODEL': 'nom-du-modele-le-plus-rapide'}):
            out = external_review.review('1.01', 'q', RESULT, 'La ligne 7 est citée.', transport=transport,
                                         lister=lambda url, **kw: Listing())
        self.assertEqual((out['verdict'], out['model'], out['requested_model']),
                         ('FAITHFUL', 'gemini-3.5-flash-lite', 'nom-du-modele-le-plus-rapide'))

    @patch('supervisor.external_review.RETRY_AFTER_S', 0)
    def test_overloaded_provider_is_retried_once(self):
        advice = {'verdict': 'FAITHFUL', 'issues': [], 'corrected_explanation': None}
        busy = FakeTransport(advice, error='UNAVAILABLE', statuses=[503, 200])
        out = external_review.review('1.01', 'q', RESULT, 'La ligne 7 est citée.', transport=busy)
        self.assertEqual((out['verdict'], len(busy.calls)), ('FAITHFUL', 2))
        down = FakeTransport({}, status=503, error='UNAVAILABLE')
        out = external_review.review('1.01', 'q', RESULT, 'x', transport=down)
        self.assertIn('surchargé', out['reason_fr'])

    def test_provider_can_be_switched_by_environment(self):
        with patch.dict(os.environ, {'IDP_REVIEW_PROVIDER': 'openai', 'OPENAI_API_KEY': 'sk-' + 'y' * 30}):
            transport = FakeTransport({'verdict': 'FAITHFUL', 'issues': [], 'corrected_explanation': None})
            out = external_review.review('1.01', 'q', RESULT, 'La ligne 7 est citée.', transport=transport)
        self.assertIn('api.openai.com', transport.calls[0][0])
        self.assertEqual(out['provider_label'], 'OpenAI')

    def test_disabled_without_key(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(external_review.review('1.01', 'q', RESULT, 'texte')['verdict'], 'NOT_REVIEWED')

    def test_faithful_verdict_keeps_text(self):
        transport = FakeTransport({'verdict': 'FAITHFUL', 'issues': [], 'corrected_explanation': None})
        out = external_review.review('1.01', 'Pourquoi ?', RESULT, 'La ligne 7 est citée.', transport=transport)
        self.assertEqual((out['verdict'], out['correction'], out['authorizes_execution']), ('FAITHFUL', None, False))
        self.assertTrue(out['llm_called'])

    def test_valid_correction_is_kept_and_invented_numbers_are_refused(self):
        good = FakeTransport({'verdict': 'UNFAITHFUL', 'issues': ['statut faux'],
            'corrected_explanation': 'Le test échoue : AssertionError -1 != 5, ligne 7. Revue humaine requise.'})
        out = external_review.review('1.01', 'q', RESULT, 'Tout va bien.', transport=good)
        self.assertTrue(out['correction'].startswith('Le test échoue'))
        bad = FakeTransport({'verdict': 'UNFAITHFUL', 'issues': [],
            'corrected_explanation': 'Il y a 4242 erreurs confirmées.'})
        out = external_review.review('1.01', 'q', RESULT, 'Tout va bien.', transport=bad)
        self.assertIsNone(out['correction'])
        self.assertIn('invented_numbers', out['correction_refused'])

    def test_payload_is_redacted_and_key_never_returned(self):
        transport = FakeTransport({'verdict': 'FAITHFUL', 'issues': [], 'corrected_explanation': None})
        out = external_review.review('1.01', 'q', RESULT, 'La ligne 7 est citée.', transport=transport)
        sent = transport.calls[0][1]['json']['messages'][1]['content']
        self.assertNotIn('dev@example.com', sent); self.assertIn('[email]', sent)
        self.assertNotIn('\\\\chams', sent); self.assertNotIn('abc123', sent)
        self.assertIn('AssertionError: -1 != 5', sent)                 # the decisive log line is sent
        self.assertNotIn(FAKE_KEY, json.dumps(out))
        self.assertEqual(transport.calls[0][1]['json']['response_format']['type'], 'json_schema')

    def test_http_error_or_bad_json_means_not_reviewed(self):
        out = external_review.review('1.01', 'q', RESULT, 'x', transport=FakeTransport({}, status=401))
        self.assertEqual((out['verdict'], out['reason']), ('NOT_REVIEWED', 'http_401'))
        out = external_review.review('1.01', 'q', RESULT, 'x', transport=FakeTransport({'verdict': 'MAYBE'}))
        self.assertEqual(out['verdict'], 'NOT_REVIEWED')

    @patch('supervisor.external_review.RETRY_AFTER_S', 0)
    def test_quota_error_is_explained_and_not_retried_rate_limit_retried_once(self):
        quota = FakeTransport({}, status=429, error='insufficient_quota')
        out = external_review.review('1.01', 'q', RESULT, 'x', transport=quota)
        self.assertEqual((out['reason'], len(quota.calls)), ('http_429:insufficient_quota', 1))
        self.assertIn('quota', out['reason_fr'])
        self.assertNotIn('should-not-be-kept', json.dumps(out))       # upstream message never kept
        empty = FakeTransport({}, status=429, error='credit_balance_exhausted')
        out = external_review.review('1.01', 'q', RESULT, 'x', transport=empty)
        self.assertEqual(len(empty.calls), 1)
        self.assertIn('crédit épuisé', out['reason_fr'])
        advice = {'verdict': 'FAITHFUL', 'issues': [], 'corrected_explanation': None}
        busy = FakeTransport(advice, error='rate_limit_exceeded', statuses=[429, 200])
        out = external_review.review('1.01', 'q', RESULT, 'La ligne 7 est citée.', transport=busy)
        self.assertEqual((out['verdict'], len(busy.calls)), ('FAITHFUL', 2))

    def test_contradiction_before_the_identifier_is_detected(self):
        from .orchestrator import _contradicts
        self.assertTrue(_contradicts('Les données sont insuffisantes pour le résultat 4.04.', '4.04', 'SUCCEEDED'))
        self.assertFalse(_contradicts('L’analyse 1.01 est réussie. Les données de 4.03 sont insuffisantes.',
                                      '1.01', 'SUCCEEDED'))
        # Explaining a pipeline failure is not saying that the analysis failed.
        self.assertFalse(_contradicts('L’analyse 1.01 montre un échec : le test a échoué, le pipeline a échoué.',
                                      '1.01', 'SUCCEEDED'))
        self.assertTrue(_contradicts('L’analyse 1.01 est échouée.', '1.01', 'SUCCEEDED'))

    def test_final_summary_correction_cannot_contradict_a_status(self):
        from types import SimpleNamespace
        steps = [SimpleNamespace(pk=1, ordinal=3, analyzer='2.02', status='BLOCKED', evidence_ids=[], result={})]
        agentic = {'request_untrusted': 'Pourquoi ?', 'reviews': {}}
        fake = FakeOllama(synthesis={'text': 'L’analyse est bloquée faute de preuves ; revue humaine requise.'})
        lying = {'verdict': 'UNFAITHFUL', 'issues': ['x'], 'correction': 'L’analyse 2.02 est réussie.',
                 'correction_refused': [], 'model': 'm', 'provider': 'openai', 'llm_called': True, 'latency_ms': 1}
        with patch('supervisor.orchestrator.external_review.review', return_value=lying):
            final, _ = synthesize(agentic, steps, client=fake)
        self.assertEqual(final['source'], 'deterministic')      # contradicting correction rejected, verdict kept
        self.assertEqual(final['external_review']['verdict'], 'UNFAITHFUL')
