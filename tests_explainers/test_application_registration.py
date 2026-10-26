"""Exercise the registered application handler and worker without network I/O."""
import io
import queue
import threading
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from analysis_services.server_extension import AnalysisHandlerMixin, AnalysisRuntimeMixin
from model_workflow.server import Handler, Runtime


class ApplicationRegistrationTests(unittest.TestCase):
    def test_registered_mixins(self):
        self.assertTrue(issubclass(Handler, AnalysisHandlerMixin))
        self.assertTrue(issubclass(Runtime, AnalysisRuntimeMixin))

    def test_served_page_permits_and_mounts_local_module(self):
        headers = {}
        output = io.BytesIO()
        handler = SimpleNamespace(
            path='/', wfile=output, send_response=lambda status: self.assertEqual(status, 200),
            send_header=lambda key, value: headers.update({key: value}), end_headers=lambda: None)
        Handler.do_GET(handler)
        policy = headers['Content-Security-Policy'].split('script-src ', 1)[1].split(';', 1)[0]
        self.assertIn("'self'", policy.split())
        page = output.getvalue().decode('utf-8')
        self.assertIn('import {mountAnalyses} from "/analysis/assets/dashboard.js"', page)
        self.assertIn('mountAnalyses(document.body, api)', page)

    def test_registered_handler_serves_module(self):
        handler = object.__new__(Handler)
        handler.path = '/analysis/assets/dashboard.js'
        handler.wfile = io.BytesIO()
        handler.send_response = lambda status: self.assertEqual(status, 200)
        headers = {}
        handler.send_header = lambda key, value: headers.update({key: value})
        handler.end_headers = lambda: None
        handler.do_GET()
        self.assertEqual(headers['Content-Type'], 'text/javascript; charset=utf-8')
        self.assertIn(b'export function mountAnalyses', handler.wfile.getvalue())

    def test_existing_worker_dispatches_analysis_and_finishes_queue(self):
        tasks = queue.Queue()
        tasks.put('analysis-test')
        tasks.put(None)
        payload = {'_analysis': 'critical-path', 'data': {'repo': 'owner/repo', 'workflow': 'ci.yml'}}
        updates = []
        runtime = SimpleNamespace(
            queue=tasks, directory=Path('.'), lock=threading.Lock(), metrics=Counter(),
            store=SimpleNamespace(job=lambda key: {'input': payload, 'cancel_requested': False},
                                  update_job=lambda key, **fields: updates.append(fields)))
        with patch('model_workflow.server.execute_analysis') as execute:
            Runtime.work(runtime)
            execute.assert_called_once()
            self.assertEqual(execute.call_args.args[2], payload)
            self.assertFalse(execute.call_args.args[3]())
        self.assertEqual(runtime.metrics['jobs_finished'], 1)
        self.assertEqual(tasks.unfinished_tasks, 0)


if __name__ == '__main__':
    unittest.main()
