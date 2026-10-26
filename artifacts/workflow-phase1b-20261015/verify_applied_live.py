"""Applied portal + real 8005 authorization checks; isolated in-memory Django DB.

No production Django accounts, sessions or projects are created. Credentials are
read in memory from the existing backend credential file, never output/copied.
Only an empty advisory 1.04 job is submitted: this tests authorization, not AI.
Run with the portal venv Python. No packages or migrations are installed/applied
to the application database. Only the temporary test database is initialized.
"""
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys
from tempfile import TemporaryDirectory
from datetime import timedelta
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'devops_portal'), str(ROOT)]
os.environ['DJANGO_SETTINGS_MODULE'] = 'workflow.test_settings'
import django
django.setup()
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.http import Http404
from django.test import Client, TestCase, override_settings
from django.test.utils import setup_databases, teardown_databases, setup_test_environment, teardown_test_environment
from django.utils import timezone
import requests
from console.authorization import run_token, AuthorizationUnavailable, _grant_key
from console.models import WorkflowRun
from workflow.models import Project
from workflow.services.projects import create_project, get_owned_project, owned_projects

REPORT = {'scope': 'applied Django TestClient/worker + actual HTTP 8005; no browser test',
          'application_database_modified': False, 'llm_tested': False,
          'planner_tested': False, 'checks': [], 'http': [],
          'limits': ['No backend revocation/expiry endpoint: never-issued credential != revoked credential.',
                     '15-minute expiration is checked by advancing the test clock, not waiting 15 minutes.',
                     'The real advisory job has missing observations by design; no analyzer quality claim.']}
CREDENTIALS = {}
PASSWORD = secrets.token_urlsafe(32)


class AppliedLiveTests(TestCase):
    def setUp(self):
        self.runtime = TemporaryDirectory(dir=OUT)
        self.addCleanup(self.runtime.cleanup)
        self.options = override_settings(RUNTIME=Path(self.runtime.name), DEBUG=False,
            ALLOWED_HOSTS=['testserver'], PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
        self.options.enable()
        self.addCleanup(self.options.disable)
        self.alice = get_user_model().objects.create_user(username='phase1b-live-alice', password=PASSWORD)
        self.bob = get_user_model().objects.create_user(username='phase1b-live-bob', password=PASSWORD)
        self.project = create_project(self.alice, name='Isolated verification', slug='isolated')
        self.other = create_project(self.bob, name='Other owner', slug='isolated')
        self.http = []
        real_request = requests.sessions.Session.request

        def observed_request(session, method, url, *args, **kwargs):
            response = real_request(session, method, url, *args, **kwargs)
            event = {'method': method, 'path': urlsplit(url).path, 'status': response.status_code}
            self.http.append(event)
            REPORT['http'].append(event)
            return response

        self.observer = patch('requests.sessions.Session.request', new=observed_request)
        self.observer.start()
        self.addCleanup(self.observer.stop)

    def login(self, role=None, user=None):
        client = Client()
        response = client.post('/login/', {'username': (user or self.alice).username, 'password': PASSWORD})
        self.assertEqual(response.status_code, 302)
        if role:
            self.assertEqual(client.post('/login/', {'action': 'backend_connect',
                'token': CREDENTIALS[role]}).status_code, 302)
        return client

    def queued(self, client):
        inputs = {'1.04': {'decision_at': timezone.now().isoformat(), 'test_attempts': [], 'synthetic': True}}
        response = client.post('/plan/', {'stage': 'ci', 'mode': 'real', 'observations': json.dumps(inputs)})
        self.assertEqual(response.status_code, 302)
        item = WorkflowRun.objects.get(pk=response.url.rstrip('/').rsplit('/', 1)[-1])
        # Isolate authorization: a fixed one-analyzer plan bypasses LLM planning.
        item.plan['analyzers'] = ['1.04']
        item.state = 'planned'
        item.save()
        self.assertEqual(client.post(f'/runs/{item.pk}/start/').status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.state, 'queued')
        return item

    def worker(self, item):
        call_command('portal_worker', once=True, verbosity=0)
        item.refresh_from_db()

    def record(self, name, **details):
        REPORT['checks'].append({'name': name, 'passed': True, **details})

    def assert_no_secret(self):
        from django.core.serializers import serialize
        text = serialize('json', WorkflowRun.objects.all()) + serialize('json', Project.objects.all())
        for path in Path(self.runtime.name).rglob('*'):
            if path.is_file():
                text += path.read_bytes().decode('utf-8', errors='replace')
        for token in CREDENTIALS.values():
            self.assertTrue(token not in text, 'Credential leaked in business data or audit')
        self.assertTrue(PASSWORD not in text, 'Password leaked in business data or audit')

    def test_01_ownership_and_relogin_without_backend(self):
        a = self.login()
        self.assertEqual(a.get('/').status_code, 200)
        self.assertEqual(list(owned_projects(a.get('/').wsgi_request.user)), [self.project])
        b = self.login(user=self.bob)
        self.assertEqual(list(owned_projects(b.get('/').wsgi_request.user)), [self.other])
        with self.assertRaises(Http404):
            get_owned_project(self.bob, self.project.pk)
        a.post('/logout/')
        a = self.login()
        self.assertEqual(get_owned_project(a.get('/').wsgi_request.user, self.project.pk), self.project)
        self.assertIsNone(self.project.owner_key)
        self.assert_no_secret()
        self.record('ownership_isolation_relogin', project_service=True, django_views=True, phase1C_screens=False)

    def test_02_real_roles_and_same_user_two_sessions(self):
        viewer = self.login('viewer')
        operator = self.login('operator')
        rejected = self.queued(viewer)
        accepted = self.queued(operator)
        self.assertEqual(rejected.owner, accepted.owner)
        self.assertTrue(run_token(rejected) == CREDENTIALS['viewer'], 'Wrong issuing credential')
        self.assertTrue(run_token(accepted) == CREDENTIALS['operator'], 'Wrong issuing credential')
        self.worker(rejected)
        self.assertEqual(rejected.state, 'completed_with_errors')
        self.assertEqual(rejected.results['1.04']['error'], 'backend_operator_role_required')
        self.assertFalse(rejected.results['1.04'].get('job_id'))
        self.assertEqual(self.http[-1], {'method': 'POST', 'path': '/analysis/flaky-test', 'status': 403})
        self.worker(accepted)
        self.assertEqual(accepted.state, 'completed')
        self.assertEqual(accepted.results['1.04']['state'], 'completed')
        self.assertEqual(accepted.results['1.04']['result']['status'], 'needs_data')
        self.assertTrue(any(e['method'] == 'POST' and e['status'] == 202 for e in self.http))
        self.assertEqual(viewer.get('/').status_code, 200)
        self.assertEqual(operator.get('/').status_code, 200)
        self.assert_no_secret()
        self.record('real_viewer_403_operator_202_exact_sessions',
                    viewer='completed_with_errors', operator='completed', advisory_payload='expected_needs_data')

    def test_03_expiration_worker_no_other_session_fallback(self):
        client = self.login('operator')
        self.login('viewer')  # Same user, alternative session must never rescue a run.
        item = self.queued(client)
        before = len(self.http)
        with patch('console.authorization.timezone.now', return_value=timezone.now() + timedelta(seconds=901)):
            self.worker(item)
        self.assertEqual(item.state, 'completed_with_errors')
        self.assertEqual(item.results['access_error'], 'run_authorization_expired_or_revoked')
        self.assertEqual(len(self.http), before)
        self.assertEqual(client.get('/').status_code, 200)
        self.assertEqual(get_owned_project(self.alice, self.project.pk), self.project)
        self.assert_no_secret()
        self.record('worker_expiration_901_seconds_no_fallback', backend_requests_after_expiry=0)

    def test_04_token_generation_mismatch_and_identity_mismatch(self):
        client = self.login('operator')
        item = self.queued(client)
        source = client.session
        source['backend_authorization'] = {**source['backend_authorization'], 'generation': 'test-new-generation'}
        source.save()
        with self.assertRaises(AuthorizationUnavailable) as error:
            run_token(item)
        self.assertEqual(str(error.exception), 'backend_authorization_replaced')
        self.worker(item)
        self.assertEqual(item.state, 'completed_with_errors')
        item = self.queued(client)
        source = client.session
        source['_auth_user_id'] = str(self.bob.pk)
        source.save()
        with self.assertRaises(AuthorizationUnavailable) as error:
            run_token(item)
        self.assertEqual(str(error.exception), 'run_owner_mismatch')
        self.worker(item)
        self.assertEqual(item.state, 'completed_with_errors')
        self.assert_no_secret()
        self.record('old_generation_and_issuer_identity_refused', session_changes='test DB only')

    def test_05_invalid_backend_credential_and_projects_remain(self):
        client = self.login()
        invalid = 'never-issued-phase1b-' + secrets.token_hex(20)
        self.assertEqual(client.post('/login/', {'action': 'backend_connect', 'token': invalid}).status_code, 401)
        response = client.post('/plan/', {'stage': 'ci', 'mode': 'real', 'observations': '{}'})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(WorkflowRun.objects.exists())
        self.assertEqual(client.get('/').status_code, 200)
        self.assertEqual(get_owned_project(self.alice, self.project.pk), self.project)
        self.assert_no_secret()
        self.record('real_8005_invalid_credential_401_projects_accessible', genuinely_revoked_credential_tested=False)

    def test_06_disconnect_revokes_exact_context(self):
        first = self.login('operator')
        second = self.login('viewer')
        one, two = self.queued(first), self.queued(second)
        first.post('/login/', {'action': 'backend_disconnect'})
        before = len(self.http)
        self.worker(one)
        self.assertEqual(one.state, 'completed_with_errors')
        self.assertEqual(len(self.http), before)
        self.assertTrue(run_token(two) == CREDENTIALS['viewer'], 'Other session credential changed')
        self.assertEqual(first.get('/').status_code, 200)
        self.assertEqual(get_owned_project(self.alice, self.project.pk), self.project)
        self.assert_no_secret()
        self.record('local_disconnect_revokes_only_issuer_grants', backend_token_revoked=False)


def main():
    # No network bodies, token fingerprints, session keys or credentials in output.
    accounts = json.loads((ROOT / 'lab/results/hardened-service/auth.json').read_text(encoding='utf-8'))['accounts']
    for role in ('viewer', 'operator'):
        entry = next((a for a in accounts if a.get('role') == role), None)
        if entry is None:
            print('BLOCKED: required role absent: ' + role)
            return 2
        CREDENTIALS[role] = entry['token']
    setup_test_environment()
    old = setup_databases(verbosity=0, interactive=False)
    try:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(AppliedLiveTests)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        REPORT.update(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                      passed=result.wasSuccessful(), recorded_at=timezone.now().isoformat())
        # REPORT deliberately contains only static descriptions and HTTP status/path.
        raw = json.dumps(REPORT, ensure_ascii=False, indent=2).encode('utf-8')
        assert all(t.encode() not in raw for t in CREDENTIALS.values())
        (OUT / 'applied-live-results.json').write_bytes(raw)
        (OUT / 'applied-live-results.sha256').write_text(hashlib.sha256(raw).hexdigest() + '\n', encoding='ascii')
        return 0 if result.wasSuccessful() else 1
    finally:
        teardown_databases(old, verbosity=0)
        teardown_test_environment()


if __name__ == '__main__':
    raise SystemExit(main())
