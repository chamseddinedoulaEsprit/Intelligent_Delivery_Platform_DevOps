"""Real Django + Git + bounded local process; network backend is explicitly faked."""
from datetime import timedelta
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import uuid
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.http import Http404
from django.test import TestCase, Client, override_settings
from django.utils import timezone
from console.authorization import run_token, disconnect_backend, AuthorizationUnavailable
from console.services import BackendError
from console.models import WorkflowRun as BackendRun
from workflow.models import PipelineRun
from workflow.services.projects import create_project
from workflow.services.git_reader import register_repository, GitReader
from workflow.tests.fixtures import build_fixture
from delivery.models import Artifact, WorkflowEvent, AnalysisRun, InterventionProposal, ExecutionTicket
from delivery.registry import SPECS
from delivery.services.workspace import new_pipeline, queue_pipeline, work_once, analytics, propose
from delivery.services.evidence import collect_finished, import_evidence
from delivery.services.dispatch import refresh_plan, submit_analysis, sync_analysis

TOKEN = 'test-only-authorization-00000000000000001'


class WorkspaceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.fixture = TemporaryDirectory()
        cls.addClassCleanup(cls.fixture.cleanup)
        cls.fixture_path = Path(cls.fixture.name) / 'source'
        cls.shas = build_fixture(cls.fixture_path)

    @classmethod
    def setUpTestData(cls):
        cls.alice = get_user_model().objects.create_user(username='delivery-alice', password='test-only-alice')
        cls.bob = get_user_model().objects.create_user(username='delivery-bob', password='test-only-bob')

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.path = self.root / 'repo'
        shutil.copytree(self.fixture_path, self.path)
        self.settings_override = override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=(self.root,), RUNTIME=self.root)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.net = patch('requests.sessions.Session.request', side_effect=AssertionError('No real network in tests'))
        self.net.start()
        self.addCleanup(self.net.stop)
        self.project = create_project(self.alice, name='Private project A', slug='private-a')
        self.repo = register_repository(project=self.project, name='Demo', path=self.path, kind='SIMULATION', default_branch='main')
        GitReader(self.repo.pk, project_id=self.project.pk).import_commits(limit=2)
        self.client.force_login(self.alice)

    def new(self, healthy=False):
        commit = self.repo.commits.get(sha=self.shas[0 if healthy else 1])
        return new_pipeline(self.alice, self.repo.pk, commit.pk, uuid.uuid4())

    def finish(self, healthy=False):
        run = self.new(healthy)
        queue_pipeline(self.alice, run.pk)
        self.assertTrue(work_once())
        run.refresh_from_db()
        return run

    def authorize(self, client=None, token=TOKEN):
        client = client or self.client
        with patch('console.services.Backend.catalog', return_value=[]):
            self.assertEqual(client.post('/login/', {'action': 'backend_connect', 'token': token}).status_code, 302)
        return client.session

    def ready(self, run=None):
        run = run or self.finish()
        return AnalysisRun.objects.get(event__pipeline=run, analyzer='1.01')

    def evidence(self, run, kind='OBSERVATIONS', payload=None, **kwargs):
        return import_evidence(self.alice, run.pk, kind=kind, payload=payload or {'observations': [{'id': 'obs-1', 'statement': 'Measured failure'}], 'decision_at': timezone.now().isoformat()}, observed_at=timezone.now(), **kwargs)

    def test_01_all_sixteen_roles_present_without_calls(self):
        self.assertEqual(len(SPECS), 16)
        run = self.new()
        self.assertEqual(run.status, 'QUEUED')
        self.assertEqual(BackendRun.objects.count(), 0)
        self.assertFalse(ExecutionTicket.objects.exists())
        self.assertEqual(AnalysisRun.objects.get(event__pipeline=run, analyzer='1.02').status, 'READY')

    def test_02_authentication_and_user_isolation_all_resource_routes(self):
        run = self.new()
        artifact = run.evidence.first()
        urls = ['/workspace/', '/workspace/pipelines/' + str(run.pk) + '/', '/workspace/evidence/' + str(artifact.pk) + '/']
        anon = Client()
        for url in urls:
            self.assertEqual(anon.get(url).status_code, 403)
        self.client.force_login(self.bob)
        self.assertNotContains(self.client.get('/workspace/'), 'Private project A')
        for url in urls[1:]: self.assertEqual(self.client.get(url).status_code, 404)
        for suffix in ('start', 'cancel', 'refresh', 'evidence', 'interventions'):
            self.assertEqual(self.client.post(f'/workspace/pipelines/{run.pk}/{suffix}/').status_code, 404)

    def test_03_prepare_then_start_real_simulation_failure_downstream_skipped(self):
        run = self.finish()
        self.assertEqual(run.status, 'FAILED')
        self.assertEqual(run.jobs.get(job_key='tests').exit_code, 1)
        self.assertEqual(run.jobs.get(job_key='delivery').status, 'SKIPPED')
        self.assertTrue(run.events.filter(kind='job_failed').exists())
        row = self.ready(run)
        self.assertEqual(row.status, 'READY')
        self.assertIn('AssertionError', row.input_snapshot['log'])
        self.assertTrue(run.evidence.filter(kind='PIPELINE_HISTORY').exists())
        self.assertFalse(run.evidence.filter(kind='TEST_EXECUTIONS').exists())
        self.assertFalse(run.evidence.filter(kind='JOB_TIMINGS').exists())
        self.assertEqual(BackendRun.objects.count(), 0)

    def test_04_healthy_pipeline_measured_critical_path_input(self):
        run = self.finish(healthy=True)
        self.assertEqual(run.status, 'SUCCEEDED')
        row = AnalysisRun.objects.get(event__pipeline=run, analyzer='4.09')
        self.assertEqual(row.status, 'READY')
        stats = row.input_snapshot['duration_statistics']
        for job in run.jobs.all():
            self.assertEqual(stats[job.job_key]['duration_s'], job.duration_ms/1000)
            self.assertEqual(stats[job.job_key]['samples'], 1)
        self.assertTrue(row.input_snapshot['metadata']['low_confidence'])
        # Measured DAG for the backend agent route: one node per job, edges = recorded prerequisites.
        graph = row.input_snapshot['pipeline_graph']
        self.assertEqual(set(graph['nodes']), {j.job_key for j in run.jobs.all()})
        self.assertEqual({(e['from'], e['to']) for e in graph['edges']},
                         {(p.job_key, j.job_key) for j in run.jobs.all() for p in j.needs.all()})
        self.assertIn('decision_at', row.input_snapshot)

    def test_04b_critical_path_submission_uses_agent_route(self):
        from console.services import Backend
        backend = Backend('x' * 40)
        with patch.object(Backend, 'request', return_value={'job_id': 'a' * 32}) as call:
            backend.submit('4.09', {'pipeline_graph': {'nodes': {'a': 1.0}, 'edges': []},
                                    'decision_at': '2026-01-01T00:00:00+00:00', 'workflow_yaml': 'x'})
        method, path, payload = call.call_args[0]
        self.assertEqual((method, path, payload['id']), ('POST', '/api/agent-run', '4.09'))
        self.assertEqual(set(payload['data']), {'pipeline_graph', 'decision_at'})

    def test_05_request_replay_and_explicit_ticket_are_idempotent(self):
        run = self.new()
        again = new_pipeline(self.alice, self.repo.pk, run.commit_id, run.request_key)
        self.assertEqual(run.pk, again.pk)
        queue_pipeline(self.alice, run.pk); queue_pipeline(self.alice, run.pk)
        self.assertEqual(ExecutionTicket.objects.count(), 1)
        work_once()
        self.assertFalse(work_once())

    def test_06_collection_replay_preserves_immutable_evidence_and_events(self):
        run = self.finish()
        counts = Artifact.objects.count(), WorkflowEvent.objects.count(), AnalysisRun.objects.count()
        collect_finished(self.alice, run.pk); refresh_plan(self.alice, run.pk)
        self.assertEqual(counts, (Artifact.objects.count(), WorkflowEvent.objects.count(), AnalysisRun.objects.count()))
        artifact = run.evidence.first()
        artifact.payload = {'invented': True}
        with self.assertRaises(ValidationError): artifact.save()
        with self.assertRaises(ValidationError): Artifact.objects.filter(pk=artifact.pk).update(producer='overwrite')

    def test_07_missing_data_has_actionable_messages(self):
        run = self.finish()
        row = AnalysisRun.objects.get(event__pipeline=run, analyzer='3.06')
        self.assertEqual(row.status, 'WAITING_DATA')
        self.assertTrue(any('COVERAGE_REPORT' in m for m in row.missing))
        self.assertTrue(any('Connecteur' in m for m in row.missing))
        self.assertContains(self.client.get(f'/workspace/pipelines/{run.pk}/'), 'Preuves à compléter')

    def test_08_import_is_unverified_and_unblocks_only_matching_scope(self):
        run = self.finish()
        item = self.evidence(run)
        refresh_plan(self.alice, run.pk)
        self.assertEqual(item.origin, 'USER_IMPORT')
        self.assertEqual(AnalysisRun.objects.get(event__pipeline=run, analyzer='2.02').status, 'READY')
        other = self.new()
        self.assertFalse(other.evidence.filter(pk=item.pk).exists())

    def test_09_sensitive_payload_and_known_token_never_persist(self):
        run = self.new()
        before = Artifact.objects.count()
        with self.assertRaises((ValidationError, ValueError)):
            self.evidence(run, payload={'observations': TOKEN}, sensitive_values=(TOKEN,))
        with self.assertRaises((ValidationError, ValueError)):
            self.evidence(run, payload={'token': 'sensitive-data'})
        self.assertEqual(Artifact.objects.count(), before)

    def test_10_large_and_future_payloads_refused(self):
        run = self.new()
        with self.assertRaises(ValidationError): self.evidence(run, payload={'text': 'x'*200000})
        with self.assertRaises(ValidationError):
            import_evidence(self.alice, run.pk, kind='OBSERVATIONS', payload={'x': 1}, observed_at=timezone.now()+timedelta(days=1))

    def test_11_no_backend_authorization_no_analysis_batch(self):
        row = self.ready()
        with self.assertRaises(AuthorizationUnavailable): submit_analysis(self.alice, self.client.session, row.pk)
        self.assertEqual(BackendRun.objects.count(), 0)

    def test_12_exact_authorization_and_frozen_inputs(self):
        row = self.ready()
        session = self.authorize()
        with patch('console.services.Backend.catalog', return_value=[]):
            submit_analysis(self.alice, session, row.pk)
            submit_analysis(self.alice, session, row.pk)
        row.refresh_from_db()
        self.assertEqual(BackendRun.objects.count(), 1)
        self.assertEqual(run_token(row.backend_run), TOKEN)
        persisted = json.dumps(row.backend_run.plan) + json.dumps(row.backend_run.inputs) + json.dumps(row.result)
        self.assertNotIn(TOKEN, persisted)
        self.assertEqual(row.status, 'QUEUED')

    def test_13_actual_worker_backend_viewer_refusal_is_failure(self):
        row = self.ready()
        session = self.authorize()
        with patch('console.services.Backend.catalog', return_value=[]): submit_analysis(self.alice, session, row.pk)
        with patch('console.services.Backend.catalog', return_value=[]), patch('console.services.Backend.submit', side_effect=BackendError('backend_operator_role_required', 403)) as submit:
            call_command('portal_worker', once=True)
            submit.assert_called_once()
        row.refresh_from_db(); sync_analysis(row)
        self.assertEqual(row.status, 'FAILED')
        self.assertEqual(row.result, {})

    def test_14_actual_worker_valid_result_to_rendered_ui(self):
        row = self.ready()
        session = self.authorize()
        with patch('console.services.Backend.catalog', return_value=[]): submit_analysis(self.alice, session, row.pk)
        payload = {'status': 'ok', 'analysis': {'summary': 'Assertion à vérifier.'}, 'facts': {},
            'validation': {'source': 'rules', 'schema_ok': True, 'references_ok': True, 'numbers_ok': True},
            'evidence_ids': ['LOG-001'], 'authorizes_execution': False}
        with patch('console.services.Backend.catalog', return_value=[]), patch('console.services.Backend.submit', return_value={'job_id': 'a'*32}), patch('console.services.Backend.request', return_value={'state': 'completed', 'result': payload}), patch('console.management.commands.portal_worker.time.sleep'):
            call_command('portal_worker', once=True)
        self.assertEqual(self.client.post(f'/workspace/pipelines/{row.event.pipeline_id}/refresh/').status_code, 302)
        row.refresh_from_db()
        self.assertEqual(row.status, 'SUCCEEDED')
        response = self.client.get(f'/workspace/pipelines/{row.event.pipeline_id}/')
        self.assertContains(response, 'Assertion à vérifier.')
        self.assertContains(response, 'modèle non communiqué')
        self.assertNotContains(response, TOKEN)

    def test_15_revoked_authorization_not_replaced_from_other_session(self):
        row = self.ready()
        session = self.authorize()
        with patch('console.services.Backend.catalog', return_value=[]): submit_analysis(self.alice, session, row.pk)
        disconnect_backend(session)
        with patch('console.services.Backend.submit') as submit:
            call_command('portal_worker', once=True)
            submit.assert_not_called()
        row.refresh_from_db(); sync_analysis(row)
        self.assertEqual(row.status, 'FAILED')
        self.assertEqual(self.client.get('/workspace/').status_code, 200)

    def test_16_intervention_never_authorizes_execution(self):
        run = self.new()
        item = self.evidence(run, kind='ACTION_PROPOSAL', payload={'action': {'kind': 'restart'}, 'checks': {}})
        proposal = propose(self.alice, run.pk, title='Revoir une proposition', artifact_id=item.pk)
        self.assertFalse(proposal.authorizes_execution)
        self.assertFalse(ExecutionTicket.objects.exists())
        with self.assertRaises(ValidationError):
            InterventionProposal.objects.create(pipeline=run, title='Forbidden', action_artifact=item, authorizes_execution=True)

    def test_17_csrf_and_http_methods(self):
        run = self.new()
        csrf = Client(enforce_csrf_checks=True); csrf.force_login(self.alice)
        self.assertEqual(csrf.post(f'/workspace/pipelines/{run.pk}/start/').status_code, 403)
        self.assertEqual(self.client.get(f'/workspace/pipelines/{run.pk}/start/').status_code, 405)
        self.assertFalse(ExecutionTicket.objects.exists())

    def test_18_forms_reject_owner_injection(self):
        run = self.new()
        response = self.client.post(f'/workspace/repositories/{self.repo.pk}/new/', {
            'repository': self.repo.pk, 'commit': run.commit_id, 'request_key': uuid.uuid4(), 'owner_user': self.bob.pk})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(PipelineRun.objects.count(), 1)

    def test_19_analytics_measured_and_scoped(self):
        self.finish(healthy=True); self.finish()
        rows, groups = analytics(self.alice)
        self.assertEqual(len(rows), 2)
        self.assertEqual(groups[0]['success_pct'], 50)
        self.assertGreater(groups[0]['median_s'], 0)
        self.assertEqual(analytics(self.bob), ([], []))
        self.assertContains(self.client.get('/workspace/analytics/'), 'MTTR non calculé')

    def test_20_no_implicit_execution_on_get(self):
        run = self.new()
        for path in ('/workspace/', f'/workspace/pipelines/{run.pk}/', '/workspace/objectives/investigation/', '/workspace/analytics/'):
            self.assertEqual(self.client.get(path).status_code, 200)
        self.assertFalse(ExecutionTicket.objects.exists())
        self.assertEqual(BackendRun.objects.count(), 0)

    def test_21_declared_missing_reference_does_not_escape_scope(self):
        run = self.new()
        row = AnalysisRun.objects.filter(event__pipeline=run).first()
        row.evidence_ids = [str(uuid.uuid4())]
        with self.assertRaises(ValidationError): row.save()

    def test_22_real_repository_never_queued(self):
        other = self.root / 'real'
        shutil.copytree(self.fixture_path, other)
        repo = register_repository(project=self.project, name='Real', path=other, kind='REAL')
        GitReader(repo.pk, project_id=self.project.pk).import_commits(limit=1)
        with self.assertRaises(ValidationError): new_pipeline(self.alice, repo.pk, repo.commits.first().pk, uuid.uuid4())
        self.assertFalse(ExecutionTicket.objects.exists())

    def test_23_prediction_closed_after_start(self):
        run = self.finish()
        row = AnalysisRun.objects.get(event__pipeline=run, analyzer='1.02')
        self.assertEqual(row.status, 'WAITING_DATA')
        self.assertTrue(any('déjà démarré' in m for m in row.missing))

    def test_24_output_contract_cannot_authorize_execution(self):
        row = self.ready(); session = self.authorize()
        with patch('console.services.Backend.catalog', return_value=[]): submit_analysis(self.alice, session, row.pk)
        row.refresh_from_db(); batch = row.backend_run
        batch.state = 'completed'
        batch.results = {'1.01': {'state': 'completed', 'result': {'status': 'ok', 'authorizes_execution': True}}}
        batch.save(); sync_analysis(row)
        self.assertEqual(row.status, 'FAILED')
        self.assertFalse(row.result)

    def test_25_incomplete_empty_input_not_ready(self):
        run = self.new()
        from delivery.services.evidence import emit
        emit(run, 'job_failed', 'explicit-observed-failure')
        self.evidence(run, payload={'observations': [], 'decision_at': timezone.now().isoformat()})
        refresh_plan(self.alice, run.pk)
        row = AnalysisRun.objects.get(event__pipeline=run, analyzer='2.02')
        self.assertEqual(row.status, 'WAITING_DATA')

    def test_26_proposals_retain_their_own_action(self):
        run = self.new()
        from delivery.services.provenance import envelope
        def versioned_action(identifier):
            observed = timezone.now()
            payload = envelope(run, 'ACTION_PROPOSAL', {
                'action': {'id': identifier, 'kind': 'restart', 'destructive': False, 'reversible': True},
                'checks': {}, 'decision_at': observed.isoformat()}, origin='USER_IMPORT',
                producer='django_user:' + str(self.alice.pk), observed_at=observed)
            return import_evidence(self.alice, run.pk, kind='ACTION_PROPOSAL', payload=payload, observed_at=observed)
        one = versioned_action('first')
        p1 = propose(self.alice, run.pk, title='First proposal', artifact_id=one.pk)
        two = versioned_action('second')
        propose(self.alice, run.pk, title='Second proposal', artifact_id=two.pk)
        refresh_plan(self.alice, run.pk)
        row = AnalysisRun.objects.get(event__event_key='proposal:' + str(p1.pk), analyzer='2.01')
        self.assertEqual(row.input_snapshot['action']['id'], 'first')

    def test_27_failed_reference_validation_never_success(self):
        row = self.ready(); session = self.authorize()
        with patch('console.services.Backend.catalog', return_value=[]): submit_analysis(self.alice, session, row.pk)
        row.refresh_from_db(); batch = row.backend_run
        batch.state = 'completed'
        batch.results = {'1.01': {'state': 'completed', 'result': {'status': 'ok', 'validation': {'references_ok': False}}}}
        batch.save(); sync_analysis(row)
        self.assertEqual(row.status, 'FAILED')
        self.assertEqual(row.error_code, 'backend_validation_failed')

    def test_28_evidence_foreign_job_refused(self):
        run = self.new(); other = self.new()
        artifact = run.evidence.first()
        data = {k: getattr(artifact, k) for k in ('kind', 'payload', 'sha256', 'producer', 'origin', 'observed_at')}
        with self.assertRaises(ValidationError):
            Artifact.objects.create(pipeline=run, job=other.jobs.first(), dedup_key='f'*64, **data)

    def test_29_synthetic_import_label_preserved(self):
        run = self.new()
        artifact = self.evidence(run, synthetic=True)
        self.assertEqual(artifact.origin, 'SYNTHETIC_TEST')
        self.assertContains(self.client.get(f'/workspace/evidence/{artifact.pk}/'), 'SYNTHETIC_TEST')

    def test_30_integrity_tampering_detected_before_dispatch_and_display(self):
        from django.db import models
        run = self.new()
        artifact = run.evidence.get(kind='GIT_DIFF_STATS')
        models.QuerySet(model=Artifact).filter(pk=artifact.pk).update(payload={'additions': 999})
        refresh_plan(self.alice, run.pk)
        row = AnalysisRun.objects.get(event__pipeline=run, analyzer='1.02')
        self.assertEqual(row.status, 'WAITING_DATA')
        self.assertEqual(self.client.get(f'/workspace/evidence/{artifact.pk}/').status_code, 409)

    def test_31_seeded_three_commit_journey_uses_real_runner(self):
        from io import StringIO
        from workflow.models import Repository
        call_command('seed_delivery_demo', username=self.alice.username, stdout=StringIO())
        repo = Repository.objects.exclude(pk=self.repo.pk).get()
        self.assertEqual(repo.commits.count(), 3)
        observed = {}
        for label in ('healthy', 'regression', 'fixed'):
            commit = next(c for c in repo.commits.all() if c.message.strip() == label)
            response = self.client.post(f'/workspace/repositories/{repo.pk}/new/', {
                'repository': repo.pk, 'commit': commit.pk, 'request_key': uuid.uuid4()})
            self.assertEqual(response.status_code, 302)
            run = PipelineRun.objects.get(commit=commit)
            self.assertEqual(self.client.post(f'/workspace/pipelines/{run.pk}/start/').status_code, 302)
            call_command('delivery_worker', once=True)
            run.refresh_from_db()
            observed[label] = run.status
            page = self.client.get(f'/workspace/pipelines/{run.pk}/')
            self.assertContains(page, 'Faits et preuves traçables')
            self.assertTrue(run.evidence.filter(kind='JOB_LOG').exists())
        self.assertEqual(observed, {'healthy': 'SUCCEEDED', 'regression': 'FAILED', 'fixed': 'SUCCEEDED'})
        self.assertEqual(BackendRun.objects.count(), 0)
