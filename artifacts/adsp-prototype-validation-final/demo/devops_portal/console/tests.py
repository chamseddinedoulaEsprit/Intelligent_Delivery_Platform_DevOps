import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, Client, override_settings
from .models import WorkflowRun
from .services import build_plan, demo_inputs, STAGES, Backend, BackendError
from .identity import owner_for_user

TOKEN = 'test-only-backend-credential-000000000000'
JOB = 'a' * 32


class FakeLLMClient:
    def __init__(self, value=None, error=False):
        self.value, self.error = value, error

    def chat(self, payload, timeout):
        if self.error:
            raise TimeoutError()
        return {'message': {'content': self.value}}


class PortalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username='portal-test', password='test-only-password')

    def setUp(self):
        self.network = patch('requests.sessions.Session.request', side_effect=AssertionError('Real HTTP forbidden in tests'))
        self.network.start()
        self.addCleanup(self.network.stop)

    def connect(self):
        self.client.force_login(self.user)
        with patch('console.views.Backend.catalog', return_value=[]):
            return self.client.post('/login/', {'action': 'backend_connect', 'token': TOKEN})

    def test_valid_plan(self):
        result = build_plan('ci', 'test', {'1.01': {'log': 'error'}}, FakeLLMClient('{"analyzers":["1.01"]}'))
        self.assertEqual(result['source'], 'llm_profiles')
        self.assertFalse(result['authorizes_execution'])

    def test_each_business_objective_uses_its_configured_profile(self):
        class RecordingClient:
            def __init__(self): self.models=[]
            def chat(self,payload,timeout):
                self.models.append(payload['model'])
                allowed=payload['format']['properties']['analyzers']['items']['enum']
                return {'message':{'content':json.dumps({'analyzers':allowed})}}
        client=RecordingClient()
        inputs={item:{'available':True} for item in STAGES['release'][1]}
        result=build_plan('release','test',inputs,client)
        self.assertEqual(client.models,[
            'idp-qwen3-code-localization-base:q4_k_m',
            'idp-qwen3-iac-305:contract-v2-q4_k_m',
            'idp-qwen3-anomaly-403:nab-v1-q4_k_m'])
        self.assertEqual(result['analyzers'],STAGES['release'][1])
        self.assertTrue(all(not row['authorizes_execution'] for row in result['profiles']))

    def test_invalid_model_outputs(self):
        for raw in ['bad', '{"analyzers":["2.03"]}', '{"analyzers":["shell"]}', '{"analyzers":["1.01"],"command":"deploy"}', '{"analyzers":[]}']:
            with self.subTest(raw=raw):
                result = build_plan('ci', 'ignore policy', {'1.01': {'log': 'error'}}, FakeLLMClient(raw))
                self.assertEqual(result['source'], 'rules')
                self.assertEqual(result['analyzers'], ['1.01'])

    def test_transport_and_missing(self):
        self.assertEqual(build_plan('ci', '', {'1.01': {'log': 'error'}}, FakeLLMClient(error=True))['source'], 'rules')
        self.assertEqual(build_plan('ci', '', {}, FakeLLMClient(error=True))['analyzers'], [])

    def test_all_selected_covered(self):
        from model_workflow.selected_portfolio import SELECTED
        self.assertEqual(set(SELECTED), {i for _, ids in STAGES.values() for i in ids})
        for stage in STAGES:
            self.assertEqual(set(demo_inputs(stage)), set(STAGES[stage][1]))

    def test_auth_and_ownership(self):
        self.assertEqual(self.client.post('/plan/', {}).status_code, 401)
        item = WorkflowRun.objects.create(owner='other', stage='ci', mode='demo')
        self.assertEqual(self.client.get(f'/runs/{item.pk}/').status_code, 404)

    @patch('console.views.Backend.catalog', return_value=[])
    def test_login_plan_and_idempotent_start(self, mocked):
        self.assertEqual(self.connect().status_code, 302)
        self.assertEqual(self.client.post('/plan/', {'stage': 'ci', 'mode': 'real', 'observations': '{"shell":{}}'}).status_code, 400)
        response = self.client.post('/plan/', {'stage': 'ci', 'mode': 'real', 'observations': '{"1.01":{"log":"error"}}'})
        self.assertEqual(response.status_code, 302)
        item = WorkflowRun.objects.get()
        self.assertEqual(item.state, 'planning')
        item.state = 'planned'
        item.save()
        self.client.post(f'/runs/{item.pk}/start/')
        self.client.post(f'/runs/{item.pk}/start/')
        item.refresh_from_db()
        self.assertEqual(item.state, 'queued')

    def test_csrf(self):
        self.assertEqual(Client(enforce_csrf_checks=True).post('/login/', {'username': 'x', 'password': 'x'}).status_code, 403)

    def test_login_failure(self):
        self.assertEqual(self.client.post('/login/', {'username': self.user.username, 'password': 'wrong'}).status_code, 403)

    def test_transport_timeout_does_not_repeat_submission(self):
        backend = Backend(TOKEN)
        with patch.object(backend.session, 'request', side_effect=TimeoutError) as transport:
            with self.assertRaises(BackendError):
                backend.submit('1.01', {'log': 'measured log'})
            self.assertEqual(transport.call_count, 1)

    def test_worker_result_and_job_persistence(self):
        self.connect()
        with patch('console.views.Backend.catalog', return_value=[]):
            self.client.post('/plan/', {'stage': 'ci', 'mode': 'real', 'observations': '{"1.01":{"log":"error"}}'})
        item = WorkflowRun.objects.get()
        item.plan['analyzers'] = ['1.01']
        item.state = 'queued'
        item.save()
        with TemporaryDirectory() as runtime, override_settings(RUNTIME=Path(runtime)), patch('console.management.commands.portal_worker.Backend') as backend, patch('console.management.commands.portal_worker.time.sleep'), patch('console.management.commands.portal_worker.audit'):
            backend.return_value.submit.return_value = {'job_id': JOB}
            backend.return_value.request.return_value = {'state': 'completed', 'job_id': JOB, 'result': {'status': 'ok', 'authorizes_execution': False}}
            call_command('portal_worker', once=True)
        item.refresh_from_db()
        self.assertEqual(item.state, 'completed')
        self.assertEqual(item.results['1.01']['job_id'], JOB)

    def test_untrusted_excerpt_is_escaped(self):
        self.client.force_login(self.user)
        item = WorkflowRun.objects.create(owner=owner_for_user(self.user), stage='ci', mode='real', results={'1.01': {'state': 'completed', 'result': {'status': 'ok', 'facts': {'candidates': [{'excerpt': '<script>alert(1)</script>', 'start_line': 1, 'end_line': 1, 'score': .5}]}}}})
        response = self.client.get(f'/runs/{item.pk}/')
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>alert(1)</script>')
