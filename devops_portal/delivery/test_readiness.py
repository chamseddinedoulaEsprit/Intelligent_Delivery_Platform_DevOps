"""Local readiness regression tests. Git demos are synthetic; HTTP is mocked.

No LogChunks evaluation partition is read and no live database is opened.
"""
from copy import deepcopy
from datetime import timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase as UnitTestCase
from unittest.mock import patch
import json

from django.core.management import call_command, CommandError
from django.test import TestCase, override_settings
from django.utils import timezone
from console.presentation import cards, explicit_log_signals
from console.result_contract import engine_details, result_error
from console.worker_lock import worker_lock
from console.services import BackendError
from delivery.models import AnalysisRun
from delivery.services.dispatch import sync_analysis
from delivery.services.evidence import collect_finished
from delivery.management.commands.check_local_readiness import backend_health
from delivery import tests as existing


def legacy(idea='4.04'):
    return {'authorizes_execution': False, 'results': [{'idea': idea, 'status': 'review_required',
        'execution_kind': 'real_ollama', 'profile': 'reported-model', 'duration_seconds': 25.04,
        'authorizes_execution': False, 'human_review_required': True,
        'verification': {'format_valid': True, 'reference_valid': True, 'decision_agreement': True},
        'proposal': {'reason': 'Measured summary'}}]}


class MetadataTests(UnitTestCase):
    def test_legacy_llm_and_latency_are_not_lost(self):
        card = cards({'4.04': {'result': legacy()}})[0]
        self.assertEqual(card['source'], 'Explication IA')
        self.assertEqual(card['model'], 'reported-model')
        self.assertEqual(card['latency_s'], 25.04)
        self.assertTrue(card['review_required'])

    def test_configured_profile_alone_does_not_prove_execution(self):
        data = legacy()
        del data['results'][0]['execution_kind']
        self.assertNotEqual(engine_details(data, '4.04')['source'], 'Explication IA')

    def test_rejected_llm_is_visible_as_fallback(self):
        data = legacy()
        data['results'][0]['rejected_by_guard'] = True
        self.assertIn('repli', engine_details(data, '4.04')['source'])
        self.assertEqual(result_error(data, '4.04'), 'backend_validation_failed')

    def test_wrong_analyzer_is_not_displayed_as_observed_engine(self):
        self.assertEqual(result_error(legacy('4.03'), '4.04'), 'backend_contract_missing')
        self.assertEqual(engine_details(legacy('4.03'), '4.04')['model'], '')

    def test_nested_failed_guards_and_execution_are_rejected(self):
        for field in ('format_valid', 'reference_valid', 'decision_agreement'):
            data = legacy()
            data['results'][0]['verification'][field] = False
            self.assertEqual(result_error(data, '4.04'), 'backend_validation_failed')
        data = legacy()
        data['results'][0]['authorizes_execution'] = True
        self.assertEqual(result_error(data, '4.04'), 'execution_contract_refused')

    def test_malformed_legacy_fails_closed(self):
        for value in (None, 'invalid', {}, [None], [], [{'idea': '4.04', 'status': 'unknown'}]):
            self.assertTrue(result_error({'results': value}, '4.04'))

    def test_invalid_hybrid_guards_are_rejected(self):
        for value in ('invalid', [], None, {'references_ok': False}, {'numbers_ok': False}):
            self.assertEqual(result_error({'status': 'ok', 'validation': value}, '1.01'), 'backend_validation_failed')

    def test_literal_signals_preserve_statistical_ranking(self):
        log = 'test start\nFile test_app.py\n  assert add(2,3) == 5\nAssertionError: -1 != 5\nRan 1 test\n'
        payload = {'status': 'ok', 'facts': {'log': log, 'model_sha256': 'a'*64,
            'candidates': [{'excerpt': 'File test_app.py', 'score': .99, 'start_line': 2, 'end_line': 2}]},
            'validation': {'source': 'rules'}}
        original = deepcopy(payload)
        card = cards({'1.01': {'result': payload}})[0]
        self.assertEqual(payload, original)
        self.assertEqual(card['candidates'], original['facts']['candidates'])
        self.assertIn('sans explication LLM', card['source'])
        self.assertIn('AssertionError', card['log_signals'][0]['excerpt'])
        for signal in card['log_signals']:
            self.assertEqual(signal['excerpt'], '\n'.join(log.splitlines()[signal['start_line']-1:signal['end_line']]))

    def test_no_invented_error_marker(self):
        self.assertEqual(explicit_log_signals('A passing test\nRan 1 test\nOK'), [])
        self.assertLessEqual(len(explicit_log_signals('ERROR: x\n'*50000)), 3)

    def test_empty_root_cause_is_not_a_diagnosis(self):
        card = cards({'2.02': {'result': {'status': 'ok', 'analysis': {}, 'facts': {
            'candidate_services': [], 'candidate_types': [], 'observations': [{'statement': 'AssertionError'}]}}}})[0]
        self.assertTrue(card['no_conclusion'])
        self.assertIn('aucune cause', card['summary'])
        self.assertEqual(card['observations'], ['AssertionError'])

    def test_remote_health_urls_not_requested(self):
        with patch('delivery.management.commands.check_local_readiness.build_opener') as opener:
            self.assertEqual(backend_health('https://example.com'), 'unsupported_local_url')
            self.assertEqual(backend_health('http://user:password@localhost:8005'), 'unsupported_local_url')
            opener.assert_not_called()

    def test_health_failure_does_not_leak_exception_content(self):
        with patch('delivery.management.commands.check_local_readiness.build_opener', side_effect=RuntimeError('sensitive details')):
            self.assertEqual(backend_health('http://127.0.0.1:8005'), 'unavailable')

    def test_worker_lock_has_a_closed_allowlist(self):
        with self.assertRaises(ValueError):
            with worker_lock('../not-allowed'):
                self.fail('Unsafe lock accepted')

    def test_duplicate_delivery_worker_is_refused(self):
        with TemporaryDirectory() as directory, override_settings(RUNTIME=Path(directory)):
            with worker_lock('delivery-worker.lock'):
                with self.assertRaises(OSError):
                    with worker_lock('delivery-worker.lock'):
                        self.fail('Second worker lock acquired')


class ReadinessIntegrationTests(TestCase):
    # Reuse existing real Git fixture setup and journey helpers, not its test methods.
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.fixture = TemporaryDirectory()
        cls.addClassCleanup(cls.fixture.cleanup)
        cls.fixture_path = Path(cls.fixture.name) / 'source'
        cls.shas = existing.build_fixture(cls.fixture_path)
    setUpTestData = classmethod(existing.WorkspaceTests.setUpTestData.__func__)
    setUp = existing.WorkspaceTests.setUp
    new = existing.WorkspaceTests.new
    finish = existing.WorkspaceTests.finish
    ready = existing.WorkspaceTests.ready
    authorize = existing.WorkspaceTests.authorize

    def test_observations_include_actual_stdout_failure(self):
        run = self.finish()
        artifact = run.evidence.get(kind='OBSERVATIONS')
        observations = artifact.payload['observations']
        self.assertTrue(any('AssertionError: -1 != 5' in o['statement'] for o in observations))
        job = run.jobs.get(job_key='tests')
        for observation in observations:
            if 'stream' in observation:
                self.assertTrue(getattr(job, observation['stream']).startswith(observation['statement']))
        self.assertEqual(artifact.producer, 'bounded_pipeline_runner_v2')

    def test_current_run_included_in_backend_cohort_and_collection_idempotent(self):
        from delivery_agents.operations import compute
        run = self.finish()
        artifact = run.evidence.get(kind='PIPELINE_HISTORY')
        result = compute('4.04', artifact.payload)
        cohort = result['data']['cohorts'][run.manifest_sha256]
        self.assertEqual(cohort['count'], 1)
        self.assertEqual(cohort['statuses']['failed'], 1)
        self.assertEqual(result['data']['other_counts'].get('outside_period', 0), 0)
        count = run.evidence.count()
        collect_finished(self.alice, run.pk)
        self.assertEqual(run.evidence.count(), count)

    def test_anomaly_does_not_compare_aborted_to_complete_runs(self):
        for _ in range(3): self.finish(healthy=True)
        failed = self.finish()
        self.assertFalse(failed.evidence.filter(kind='METRIC_SERIES').exists())
        self.assertIn('trois exécutions', ' '.join(AnalysisRun.objects.get(event__pipeline=failed, analyzer='4.03').missing))
        healthy = self.finish(healthy=True)
        metrics = healthy.evidence.get(kind='METRIC_SERIES').payload
        self.assertEqual(len(metrics['history']), 3)
        self.assertEqual(metrics['metadata']['cohort_size'], 3)
        self.assertTrue(all(x['available_at'] < healthy.started_at.isoformat() for x in metrics['history']))

    def test_absent_authorization_has_direct_link_and_no_submission(self):
        row = self.ready()
        with patch('console.services.Backend.catalog') as catalog:
            response = self.client.post(f'/workspace/analyses/{row.pk}/submit/')
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, 'Aucune autorisation backend utilisable', status_code=403)
        self.assertContains(response, 'Connexion backend', status_code=403)
        catalog.assert_not_called()

    def test_backend_failures_have_distinct_messages(self):
        row = self.ready()
        self.authorize()
        for code, status, text in [('backend_unavailable', None, 'ne répond pas'),
                ('backend_unauthorized', 401, 'refuse le jeton'),
                ('backend_operator_role_required', 403, 'refuse cette opération'),
                ('backend_rate_limited', 429, 'limite temporairement')]:
            with self.subTest(code=code), patch('console.services.Backend.catalog', side_effect=BackendError(code, status)):
                response = self.client.post(f'/workspace/analyses/{row.pk}/submit/')
                self.assertContains(response, text, status_code=status or 503)
                self.assertNotContains(response, existing.TOKEN, status_code=status or 503)
        row.refresh_from_db()
        self.assertIsNone(row.backend_run_id)

    def test_llm_metadata_rendered_for_existing_stored_results_without_rewrite(self):
        run = self.finish()
        row = AnalysisRun.objects.get(event__pipeline=run, analyzer='4.04')
        row.result, row.status = legacy(), 'SUCCEEDED'
        row.save()
        before = row.updated_at
        response = self.client.get(f'/workspace/pipelines/{run.pk}/')
        self.assertContains(response, 'Explication IA')
        self.assertContains(response, 'reported-model')
        self.assertContains(response, 'revue humaine requise')
        row.refresh_from_db()
        self.assertEqual(row.updated_at, before)

    def test_lack_of_cause_and_untrusted_observations_render_safely(self):
        run = self.finish()
        row = AnalysisRun.objects.get(event__pipeline=run, analyzer='2.02')
        row.status = 'SUCCEEDED'
        row.result = {'status': 'ok', 'facts': {'candidate_services': [], 'candidate_types': [],
            'observations': [{'statement': '<script>alert(1)</script>'}]}, 'validation': {'source': 'rules'}}
        row.save()
        response = self.client.get(f'/workspace/pipelines/{run.pk}/')
        self.assertContains(response, 'aucune cause identifiée')
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>alert(1)</script>')

    def test_nested_guard_failure_cannot_be_marked_succeeded(self):
        from console.models import WorkflowRun
        from console.identity import owner_for_user
        run = self.finish()
        row = AnalysisRun.objects.get(event__pipeline=run, analyzer='4.04')
        data = legacy()
        data['results'][0]['verification']['reference_valid'] = False
        row.backend_run = WorkflowRun.objects.create(owner=owner_for_user(self.alice), stage='ci', mode='demo',
            state='completed', results={'4.04': {'state': 'completed', 'result': data}})
        row.status = 'QUEUED'
        row.save()
        sync_analysis(row)
        self.assertEqual(row.status, 'FAILED')
        self.assertEqual(row.error_code, 'backend_validation_failed')

    def test_readiness_does_not_call_network_by_default(self):
        stdout = StringIO()
        with patch('delivery.management.commands.check_local_readiness.backend_health') as health:
            call_command('check_local_readiness', stdout=stdout)
        health.assert_not_called()
        self.assertEqual(json.loads(stdout.getvalue())['authorization'], 'personal_session_not_inspected')

    def test_readiness_reports_unavailable_backend(self):
        with patch('delivery.management.commands.check_local_readiness.backend_health', return_value='unavailable'):
            with self.assertRaises(CommandError):
                call_command('check_local_readiness', network=True, stdout=StringIO())
