"""Exercise the actual presentation handler/worker offline with unit accounts."""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from model_workflow.server import Handler, Runtime as PresentationRuntime
from tests_hybrid.test_api_ui import Runtime as UnitRuntime, Harness


class PresentationHarness(Handler):
    def __init__(self, runtime, path, value, token='UNIT_TOKEN_NOT_REAL'):
        fixture = Harness(runtime, path, value, token)
        self.__dict__.update(fixture.__dict__)
        self.wfile = BytesIO()
        self.response_headers = {}

    def sendj(self, value, status=200):
        self.response = status, value

    def send_response(self, status):
        self.status_code = status

    def send_header(self, name, value):
        self.response_headers[name] = value

    def end_headers(self):
        pass


class PresentationIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.runtime = UnitRuntime(self.tmp.name)
        for name in ('requests.sessions.Session.request', 'cicd_critical_path.github.urlopen'):
            patcher = patch(name, side_effect=AssertionError('network forbidden'))
            patcher.start(); self.addCleanup(patcher.stop)

    def test_all_four_routes_use_hybrid_queue_and_actual_worker(self):
        cases = {'critical-path': {'repo': 'unit/repo', 'workflow': 'ci.yml'},
                 'change-coverage': {'base': 'HEAD', 'head': 'HEAD', 'coverage_path': 'missing.json'},
                 'failure-excerpt': {'log': 'ERROR: failed\n'},
                 'flaky-test': {'decision_at': '2026-01-02T00:00:00Z', 'test_attempts': []}}
        keys = []
        for kind, data in cases.items():
            with self.subTest(kind=kind):
                handler = PresentationHarness(self.runtime, '/analysis/' + kind, data)
                handler.do_POST()
                self.assertEqual(handler.response[0], 202)
                key = handler.response[1]['job_id']; keys.append(key)
                self.assertEqual(self.runtime.store.job(key)['input']['_hybrid_analysis'], kind)
                # Test queue size is two: drain the actual worker after each task.
                self.runtime.queue.put_nowait(None)
                with patch.dict('os.environ', {'LLM_MODEL': ''}), patch('hybrid_analyzers.critical_path.collect',
                        side_effect=__import__('cicd_critical_path.algorithm', fromlist=['MissingData']).MissingData('unit absent timings')):
                    PresentationRuntime.work(self.runtime)
                job = self.runtime.store.job(key)
                self.assertEqual(job['state'], 'completed')
                self.assertIn(job['result']['status'], ('ok', 'needs_data'))
                self.assertFalse(job['result']['authorizes_execution'])
        self.assertEqual(self.runtime.metrics['jobs_finished'], 4)

    def test_actual_handler_rejects_invalid_auth(self):
        handler = PresentationHarness(self.runtime, '/analysis/critical-path', {}, token='bad')
        handler.do_POST()
        self.assertEqual(handler.response[0], 401)
        self.assertTrue(self.runtime.queue.empty())

    def test_actual_page_loads_new_component_and_asset_is_served(self):
        handler = PresentationHarness(self.runtime, '/', {})
        handler.do_GET()
        self.assertEqual(handler.status_code, 200)
        self.assertIn(b'/analysis/assets/selected-dashboard.js', handler.wfile.getvalue())
        self.assertNotIn(b'mountAnalyses(document.body, api)', handler.wfile.getvalue())
        self.assertIn("'self'", handler.response_headers['Content-Security-Policy'])
        handler = PresentationHarness(self.runtime, '/analysis/assets/hybrid-dashboard.js', {})
        handler.do_GET()
        self.assertEqual(handler.status_code, 200)
        self.assertEqual(handler.wfile.getvalue(), Path('hybrid_analyzers/dashboard.js').read_bytes())


if __name__ == '__main__':
    unittest.main()
