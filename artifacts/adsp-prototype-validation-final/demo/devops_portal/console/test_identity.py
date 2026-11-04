from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
import json

from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.http import Http404
from django.test import TestCase, Client, override_settings
from django.utils import timezone

from .authorization import run_token, AuthorizationUnavailable
from .identity import owner_for_user
from .models import WorkflowRun
from .services import Backend, BackendError
from workflow.services.projects import create_project, get_owned_project, owned_projects

TOKEN_A = 'test-only-personal-token-A-000000000000'
TOKEN_B = 'test-only-personal-token-B-000000000000'
JOB = 'b' * 32


class IdentityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = get_user_model().objects.create_user(username='alice', password='test-only-password-alice')
        cls.bob = get_user_model().objects.create_user(username='bob', password='test-only-password-bob')

    def setUp(self):
        self.no_network = patch('requests.sessions.Session.request', side_effect=AssertionError('Real HTTP forbidden in tests'))
        self.no_network.start()
        self.addCleanup(self.no_network.stop)

    def login(self, client=None, user=None, token=None):
        client, user = client or self.client, user or self.alice
        client.force_login(user)
        if token:
            with patch('console.views.Backend.catalog', return_value=[]):
                self.assertEqual(client.post('/login/', {'action': 'backend_connect', 'token': token}).status_code, 302)
        return client

    def new_run(self, client=None):
        client = client or self.client
        with patch('console.views.Backend.catalog', return_value=[]):
            response = client.post('/plan/', {'stage': 'ci', 'mode': 'real', 'observations': '{"1.01":{"log":"AssertionError"}}'})
        self.assertEqual(response.status_code, 302)
        return WorkflowRun.objects.get(pk=response.url.rstrip('/').rsplit('/', 1)[-1])

    def queued(self):
        self.login(token=TOKEN_A)
        item = self.new_run()
        item.plan['analyzers'] = ['1.01', '1.04']
        item.state = 'queued'
        item.save()
        return item

    def worker(self, backend=None):
        with TemporaryDirectory() as runtime, override_settings(RUNTIME=Path(runtime)), patch('console.management.commands.portal_worker.time.sleep'), patch('console.management.commands.portal_worker.audit'), patch('console.management.commands.portal_worker.Backend', backend or Mock()) as mock:
            call_command('portal_worker', once=True)
            return mock

    def test_django_login_needs_no_backend_and_identity_survives_relogin(self):
        project = create_project(self.alice, name='Owned', slug='owned')
        with patch('console.views.Backend') as backend:
            self.assertEqual(self.client.post('/login/', {'username': 'alice', 'password': 'test-only-password-alice'}).status_code, 302)
            first = owner_for_user(self.client.get('/').wsgi_request.user)
            self.client.post('/logout/')
            self.client.post('/login/', {'username': 'alice', 'password': 'test-only-password-alice'})
            self.assertEqual(first, owner_for_user(self.client.get('/').wsgi_request.user))
            backend.assert_not_called()
        self.assertEqual(get_owned_project(self.alice, project.pk), project)
        self.assertIsNone(project.owner_key)

    def test_projects_isolated_even_for_staff_and_backend_down(self):
        project = create_project(self.alice, name='Owned', slug='same')
        other = create_project(self.bob, name='Other', slug='same')
        self.assertEqual(list(owned_projects(self.alice)), [project])
        with self.assertRaises(Http404):
            get_owned_project(self.bob, project.pk)
        self.bob.is_superuser = True
        self.bob.save()
        with self.assertRaises(Http404):
            get_owned_project(self.bob, project.pk)
        self.assertEqual(get_owned_project(self.bob, other.pk), other)
        with self.assertRaises(TypeError):
            create_project(self.alice, name='Injected', slug='inject', owner_user=self.bob)
        from django.contrib.auth.models import AnonymousUser
        with self.assertRaises(PermissionDenied):
            owned_projects(AnonymousUser())

    def test_missing_backend_does_not_create_a_run(self):
        self.login()
        self.assertEqual(self.client.get('/').status_code, 200)
        response = self.client.post('/plan/', {'stage': 'ci', 'mode': 'real', 'observations': '{}'})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(WorkflowRun.objects.exists())

    def test_unavailable_or_revoked_backend_prevents_new_runs(self):
        self.login(token=TOKEN_A)
        for exc in (BackendError('backend_unavailable'), BackendError('backend_unauthorized', 401)):
            with self.subTest(code=exc.code), patch('console.views.Backend.catalog', side_effect=exc):
                response = self.client.post('/plan/', {'stage': 'ci', 'mode': 'real', 'observations': '{}'})
                self.assertEqual(response.status_code, exc.portal_status)
                self.assertFalse(WorkflowRun.objects.exists())
                self.assertEqual(self.client.get('/').status_code, 200)

    def test_cross_user_runs_hidden_and_legacy_owners_not_claimed(self):
        legacy = WorkflowRun.objects.create(owner='old-random-owner', stage='ci', mode='demo', state='queued')
        self.login(token=TOKEN_A)
        item = self.new_run()
        self.login(user=self.bob)
        self.assertEqual(self.client.get(f'/runs/{item.pk}/').status_code, 404)
        self.assertEqual(self.client.post(f'/runs/{item.pk}/start/').status_code, 404)
        self.assertEqual(self.client.get(f'/runs/{legacy.pk}/').status_code, 404)
        item.state = 'planned'
        item.save()
        self.worker()
        legacy.refresh_from_db()
        self.assertEqual(legacy.owner, 'old-random-owner')
        self.assertEqual(legacy.state, 'queued')

    def test_same_user_two_sessions_never_share_credentials(self):
        self.login(token=TOKEN_A)
        first = self.new_run()
        other = self.login(Client(), token=TOKEN_B)
        second = self.new_run(other)
        self.assertEqual(first.owner, second.owner)
        self.assertEqual(run_token(first), TOKEN_A)
        self.assertEqual(run_token(second), TOKEN_B)
        self.client.post('/login/', {'action': 'backend_disconnect'})
        with self.assertRaises(AuthorizationUnavailable):
            run_token(first)
        self.assertEqual(run_token(second), TOKEN_B)

    def test_logout_invalidates_grant_without_reassigning_owner(self):
        self.login(token=TOKEN_A)
        item = self.new_run()
        self.client.post('/logout/')
        with self.assertRaises(AuthorizationUnavailable):
            run_token(item)
        item.refresh_from_db()
        self.assertEqual(item.owner, owner_for_user(self.alice))

    def test_rotating_token_keeps_projects_but_invalidates_old_grant(self):
        project = create_project(self.alice, name='P', slug='p')
        self.login(token=TOKEN_A)
        item = self.new_run()
        with patch('console.views.Backend.catalog', return_value=[]):
            self.client.post('/login/', {'action': 'backend_connect', 'token': TOKEN_B})
        with self.assertRaises(AuthorizationUnavailable):
            run_token(item)
        second = self.new_run()
        self.assertEqual(run_token(second), TOKEN_B)
        self.assertEqual(second.owner, item.owner)
        self.assertEqual(get_owned_project(self.alice, project.pk), project)

    def test_deleted_session_expiry_inactive_user_and_password_change_revoke(self):
        self.login(token=TOKEN_A)
        item = self.new_run()
        self.alice.set_password('changed-only-in-test')
        self.alice.save()
        with self.assertRaises(AuthorizationUnavailable):
            run_token(item)
        self.login(token=TOKEN_A)
        item = self.new_run()
        get_user_model().objects.filter(pk=self.alice.pk).update(is_active=False)
        with self.assertRaises(AuthorizationUnavailable):
            run_token(item)

    def test_expired_authorization_and_tampered_binding_fail_closed(self):
        self.login(token=TOKEN_A)
        item = self.new_run()
        changed = dict(item.plan['access_context'])
        item.plan['access_context']['run_id'] = 'wrong-run'
        with self.assertRaises(AuthorizationUnavailable):
            run_token(item)
        item.plan['access_context'] = changed
        Session.objects.exclude(session_key=self.client.session.session_key).update(expire_date=timezone.now() - timedelta(seconds=1))
        with self.assertRaises(AuthorizationUnavailable):
            run_token(item)

    def test_secrets_not_in_business_records_or_authorization_reference(self):
        self.login(token=TOKEN_A)
        item = self.new_run()
        stored = json.dumps({'owner': item.owner, 'inputs': item.inputs, 'plan': item.plan, 'results': item.results})
        self.assertNotIn(TOKEN_A, stored)
        self.assertNotIn(self.client.session.session_key, stored)
        with patch('console.views.Backend.catalog', return_value=[]):
            response = self.client.post('/plan/', {'stage': 'ci', 'mode': 'real', 'intent': TOKEN_A, 'observations': '{}'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(WorkflowRun.objects.count(), 1)

    def test_worker_planning_preserves_exact_authorization(self):
        self.login(token=TOKEN_A)
        item = self.new_run()
        expected = item.plan['access_context']
        with patch('console.management.commands.portal_worker.build_plan', return_value={'analyzers': ['1.01'], 'source': 'rules'}):
            self.worker()
        item.refresh_from_db()
        self.assertEqual(item.state, 'planned')
        self.assertEqual(item.plan['access_context'], expected)
        self.assertEqual(run_token(item), TOKEN_A)

    def test_backend_403_not_bypassed_and_remaining_calls_not_started(self):
        item = self.queued()
        backend = Mock()
        backend.return_value.submit.side_effect = BackendError('backend_operator_role_required', 403)
        self.worker(backend)
        item.refresh_from_db()
        self.assertEqual(item.state, 'completed_with_errors')
        self.assertEqual(backend.return_value.submit.call_count, 1)
        self.assertEqual(item.results['1.01']['error'], 'backend_operator_role_required')
        self.assertEqual(item.results['1.04']['state'], 'not_started')

    def test_worker_does_not_switch_to_another_session_after_logout(self):
        item = self.queued()
        self.login(Client(), token=TOKEN_B)
        self.client.post('/logout/')
        backend = self.worker()
        backend.assert_not_called()
        item.refresh_from_db()
        self.assertEqual(item.state, 'completed_with_errors')

    def test_backend_errors_are_sanitized_and_posts_are_not_retried(self):
        backend = Backend(TOKEN_A)
        with patch.object(backend.session, 'request', return_value=Mock(status_code=403)) as transport:
            with self.assertRaises(BackendError) as error:
                backend.submit('1.01', {'log': 'error'})
        self.assertEqual(str(error.exception), 'backend_operator_role_required')
        self.assertEqual(transport.call_count, 1)

    def test_worker_redacts_echoed_secret_in_result_and_audit(self):
        item = self.queued()
        item.plan['analyzers'] = ['1.01']
        item.save()
        with TemporaryDirectory() as runtime, override_settings(RUNTIME=Path(runtime)), patch('console.management.commands.portal_worker.Backend') as backend, patch('console.management.commands.portal_worker.time.sleep'):
            backend.return_value.submit.return_value = {'job_id': JOB}
            backend.return_value.request.return_value = {'state': 'completed', 'job_id': JOB, 'result': {'status': 'ok', 'analysis': {'text': TOKEN_A}}}
            call_command('portal_worker', once=True)
            for path in (Path(runtime) / 'audit').glob('*'):
                self.assertNotIn(TOKEN_A, path.read_text())
        item.refresh_from_db()
        self.assertNotIn(TOKEN_A, json.dumps(item.results))
        self.assertIn('[REDACTED]', json.dumps(item.results))

    def test_restart_resumes_a_running_batch_without_a_second_post(self):
        # Real case: the worker was restarted while 4.09 was running; the batch stayed 'running' forever.
        item = self.queued()
        item.state = 'running'
        item.results = {'1.01': {'job_id': JOB, 'state': 'submitted'}, '1.04': {'state': 'submitting'}}
        item.save()
        backend = Mock()
        backend.return_value.request.return_value = {'state': 'completed', 'job_id': JOB, 'result': {'status': 'ok'}}
        self.worker(backend)
        item.refresh_from_db()
        backend.return_value.submit.assert_not_called()                     # GET only, never a new submission
        backend.return_value.request.assert_called_with('GET', '/api/jobs/' + JOB)
        self.assertEqual(item.results['1.01']['state'], 'completed')
        self.assertEqual(item.results['1.04']['state'], 'interrupted_check_existing_job')
        self.assertEqual(item.state, 'completed_with_errors')

    def test_login_by_token_only_is_no_longer_an_identity(self):
        response = self.client.post('/login/', {'token': TOKEN_A})
        self.assertEqual(response.status_code, 403)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(self.client.post('/login/', {'action': 'backend_connect', 'token': TOKEN_A}).status_code, 401)

    def test_deleted_issuer_session_cannot_fall_back_to_another_login(self):
        self.login(token=TOKEN_A)
        item = self.new_run()
        self.login(Client(), token=TOKEN_B)
        Session.objects.filter(session_key=self.client.session.session_key).delete()
        with self.assertRaises(AuthorizationUnavailable):
            run_token(item)

    def test_start_backend_failure_does_not_enqueue_or_replace_binding(self):
        self.login(token=TOKEN_A)
        item = self.new_run()
        item.state = 'planned'
        item.save()
        binding = dict(item.plan['access_context'])
        with patch('console.views.Backend.catalog', side_effect=BackendError('backend_unauthorized', 401)):
            response = self.client.post(f'/runs/{item.pk}/start/')
        self.assertEqual(response.status_code, 401)
        item.refresh_from_db()
        self.assertEqual(item.state, 'planned')
        self.assertEqual(item.plan['access_context'], binding)

    def test_worker_distinguishes_failed_job_from_partial_result(self):
        for job_state, payload_status, expected in [('failed', 'error', 'completed_with_errors'), ('completed', 'needs_data', 'completed')]:
            with self.subTest(job_state=job_state):
                item = self.queued()
                item.plan['analyzers'] = ['1.01']
                item.save()
                backend = Mock()
                backend.return_value.submit.return_value = {'job_id': JOB}
                backend.return_value.request.return_value = {'state': job_state, 'job_id': JOB, 'result': {'status': payload_status}}
                self.worker(backend)
                item.refresh_from_db()
                self.assertEqual(item.state, expected)

    def test_posted_owner_is_ignored_and_secret_is_not_echoed_on_connection_error(self):
        self.login(token=TOKEN_A)
        with patch('console.views.Backend.catalog', return_value=[]):
            response = self.client.post('/plan/', {'stage': 'ci', 'mode': 'real', 'observations': '{}', 'owner': owner_for_user(self.bob), 'user_id': self.bob.pk})
        item = WorkflowRun.objects.get(pk=response.url.rstrip('/').rsplit('/', 1)[-1])
        self.assertEqual(item.owner, owner_for_user(self.alice))
        with patch('console.views.Backend.catalog', side_effect=BackendError('backend_unavailable')):
            response = self.client.post('/login/', {'action': 'backend_connect', 'token': TOKEN_B})
        self.assertEqual(response.status_code, 503)
        self.assertNotContains(response, TOKEN_B, status_code=503)
