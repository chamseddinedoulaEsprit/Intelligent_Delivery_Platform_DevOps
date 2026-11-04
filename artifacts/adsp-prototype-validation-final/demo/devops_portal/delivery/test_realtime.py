"""Read-only WebSocket push: authentication, ownership, origin check, no mutation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from asgiref.sync import async_to_sync
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from delivery import tests as existing
from delivery.models import AnalysisRun
from portal.asgi import application, websocket_routes


class RealtimeTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass(); cls.fixture = TemporaryDirectory(); cls.addClassCleanup(cls.fixture.cleanup)
        cls.fixture_path = Path(cls.fixture.name) / 'source'; cls.shas = existing.build_fixture(cls.fixture_path)
    setUpTestData = classmethod(existing.WorkspaceTests.setUpTestData.__func__)
    setUp = existing.WorkspaceTests.setUp
    new = existing.WorkspaceTests.new
    finish = existing.WorkspaceTests.finish
    ready = existing.WorkspaceTests.ready
    authorize = existing.WorkspaceTests.authorize

    def test_worker_publishes_results_without_any_refresh_click(self):
        from django.core.management import call_command
        from delivery.services.dispatch import submit_analysis
        row = self.ready(); session = self.authorize()
        with patch('console.services.Backend.catalog', return_value=[]):
            submit_analysis(self.alice, session, row.pk)
        payload = {'status': 'ok', 'analysis': {'summary': 'Assertion à vérifier.'}, 'facts': {},
                   'validation': {'source': 'rules', 'schema_ok': True, 'references_ok': True, 'numbers_ok': True},
                   'evidence_ids': ['LOG-001'], 'authorizes_execution': False}
        with patch('console.services.Backend.catalog', return_value=[]), \
             patch('console.services.Backend.submit', return_value={'job_id': 'a' * 32}), \
             patch('console.services.Backend.request', return_value={'state': 'completed', 'result': payload}), \
             patch('console.management.commands.portal_worker.time.sleep'):
            call_command('portal_worker', once=True)
        row.refresh_from_db()
        self.assertEqual(row.status, 'SUCCEEDED')   # synced by the worker: no "Actualiser" POST needed

    def session(self, path, user):
        async def run():
            communicator = WebsocketCommunicator(URLRouter(websocket_routes), path)
            communicator.scope['user'] = user
            connected, code = await communicator.connect()
            message = await communicator.receive_json_from(timeout=5) if connected else None
            if connected:
                await communicator.send_to(text_data='{"action": "delete"}')   # must be ignored
                await communicator.disconnect()
            return connected, code, message
        return async_to_sync(run)()

    def test_owner_receives_snapshot_without_mutation(self):
        run = self.finish()
        before = list(AnalysisRun.objects.filter(event__pipeline=run).values_list('pk', 'status', 'result'))
        connected, _, message = self.session(f'/ws/pipelines/{run.pk}/', self.alice)
        self.assertTrue(connected)
        self.assertEqual(message['status'], run.status)
        self.assertIn('version', message)
        self.assertNotIn('result', str(message.get('analyses', [])))   # states only, never raw results
        after = list(AnalysisRun.objects.filter(event__pipeline=run).values_list('pk', 'status', 'result'))
        self.assertEqual(before, after)

    def test_anonymous_and_other_owner_are_refused(self):
        run = self.finish()
        self.assertEqual(self.session(f'/ws/pipelines/{run.pk}/', AnonymousUser())[:2], (False, 4401))
        self.assertEqual(self.session(f'/ws/pipelines/{run.pk}/', self.bob)[:2], (False, 4403))

    def test_state_change_is_pushed(self):
        run = self.finish()

        async def scenario():
            communicator = WebsocketCommunicator(URLRouter(websocket_routes), f'/ws/pipelines/{run.pk}/')
            communicator.scope['user'] = self.alice
            await communicator.connect()
            first = await communicator.receive_json_from(timeout=5)
            changed = {**first, 'version': 'changed', 'status': 'SUCCEEDED'}
            with patch('delivery.realtime.PipelineConsumer.snapshot', return_value=changed):
                pushed = await communicator.receive_json_from(timeout=5)
            await communicator.disconnect()
            return first, pushed

        with patch('delivery.realtime.INTERVAL_S', 0.05):
            first, pushed = async_to_sync(scenario)()
        self.assertNotEqual(first['version'], pushed['version'])
        self.assertEqual(pushed['status'], 'SUCCEEDED')

    def test_agent_fingerprint_changes_when_a_result_arrives(self):
        # Regression: a result arriving after the authorization changed no investigation row, so the
        # socket pushed nothing and the page never continued; the Agent then ran out of time.
        import uuid
        from django.utils import timezone
        from delivery.ui import investigation_snapshot
        from supervisor.models import Investigation
        run = self.finish(); now = timezone.now()
        inv = Investigation.objects.create(pipeline=run, requested_by=self.alice, request_key=uuid.uuid4(),
            goal='failed_pipeline', status='WAITING_APPROVAL', started_at=now, deadline_at=now,
            summary={'agentic_orchestrator': {'version': 2, 'trace': []}})
        waiting = investigation_snapshot(inv, False, False)
        arrived = investigation_snapshot(inv, True, True)
        self.assertNotEqual(waiting['version'], arrived['version'])
        self.assertTrue(arrived['work_available'])
        # No specialist step waits for a human: a reopened, running loop stays active (poll fallback).
        self.assertTrue(arrived['active'])

    def test_user_channel_sends_only_a_fingerprint_that_changes_with_data(self):
        from delivery.ui import user_snapshot
        run = self.finish()
        connected, _, message = self.session('/ws/live/', self.alice)
        self.assertTrue(connected)
        self.assertEqual(set(message), {'version'})   # nothing but a hash leaves the server
        self.assertEqual(self.session('/ws/live/', AnonymousUser())[:2], (False, 4401))
        before, other = user_snapshot(self.alice)['version'], user_snapshot(self.bob)['version']
        row = AnalysisRun.objects.filter(event__pipeline=run).first()
        AnalysisRun.objects.filter(pk=row.pk).update(status='FAILED' if row.status != 'FAILED' else 'SUCCEEDED')   # bulk update: no updated_at
        self.assertNotEqual(user_snapshot(self.alice)['version'], before)
        self.assertEqual(user_snapshot(self.bob)['version'], other)   # another user's page is not woken up

    def test_pages_declare_the_live_channel_only_when_signed_in(self):
        self.client.force_login(self.alice)
        self.assertContains(self.client.get('/workspace/'), 'data-live="/ws/live/"')
        self.client.logout()
        self.assertNotContains(self.client.get('/', follow=True), 'data-live=')

    def test_cross_site_origin_is_rejected(self):
        run = self.finish()

        async def attempt():
            communicator = WebsocketCommunicator(application, f'/ws/pipelines/{run.pk}/',
                                                 headers=[(b'origin', b'http://evil.example')])
            connected, _ = await communicator.connect()
            return connected
        self.assertFalse(async_to_sync(attempt)())
