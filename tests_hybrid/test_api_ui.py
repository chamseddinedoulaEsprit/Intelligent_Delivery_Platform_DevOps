"""Handler/queue tests in memory; no sockets, HTTP calls, or browser network."""
from collections import Counter
from email.message import Message
from io import BytesIO
import json
from pathlib import Path
import queue
import shutil
import subprocess
import tempfile
import threading
import types
import unittest
from unittest.mock import patch

from hybrid_analyzers.api_extension import HybridHandlerMixin, HybridRuntimeMixin, execute_hybrid_analysis
from platform_lab.api import Handler
from platform_lab.store import Store


class Runtime(HybridRuntimeMixin):
    def __init__(self, path):
        self.directory = Path(path)
        self.lock = threading.Lock()
        self.queue = queue.Queue(maxsize=2)
        self.store = Store(self.directory / 'unit.sqlite')
        self.metrics = Counter()
        self.shutting_down = False
        self.body_limit = 10000
    def account(self, token):
        return {'name': 'unit-operator', 'role': 'operator'} if token == 'UNIT_TOKEN_NOT_REAL' else None
    def quota(self, owner): return True


class Parent:
    def do_POST(self): self.delegated = True


class Harness(HybridHandlerMixin, Parent):
    auth = Handler.auth  # Use actual application's bearer/role/quota logic.
    def __init__(self, runtime, path, value, token='UNIT_TOKEN_NOT_REAL'):
        self.path = path
        self.headers = Message()
        self.headers['Authorization'] = 'Bearer ' + token
        self.headers['Content-Type'] = 'application/json'
        raw = json.dumps(value).encode()
        self.headers['Content-Length'] = str(len(raw))
        self.rfile = BytesIO(raw)
        self.server = types.SimpleNamespace(runtime=runtime, server_port=8003)
        self.response = None
    def sendj(self, value, status=200): self.response = status, value


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.runtime = Runtime(self.tmp.name)
        for target in ('requests.sessions.Session.request', 'cicd_critical_path.github.urlopen'):
            blocker = patch(target, side_effect=AssertionError('network forbidden'))
            blocker.start(); self.addCleanup(blocker.stop)

    def test_valid_auth_queued_and_executed_in_existing_worker(self):
        handler = Harness(self.runtime, '/analysis/failure-excerpt', {'log': 'ERROR failed\n'})
        handler.do_POST(); self.assertEqual(handler.response[0], 202)
        key = handler.response[1]['job_id']
        self.assertEqual(self.runtime.queue.get_nowait(), key)
        payload = self.runtime.store.job(key)['input']
        with patch.dict('os.environ', {'LLM_MODEL': ''}):
            result = execute_hybrid_analysis(self.runtime, key, payload, lambda: False)
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(self.runtime.store.job(key)['state'], 'completed')
        self.assertFalse(result['authorizes_execution'])

    def test_invalid_auth_no_submission(self):
        handler = Harness(self.runtime, '/analysis/failure-excerpt', {'log': 'error'}, token='bad')
        handler.do_POST(); self.assertEqual(handler.response[0], 401)
        self.assertTrue(self.runtime.queue.empty())

    def test_viewer_cannot_submit(self):
        self.runtime.account = lambda token: {'name': 'viewer', 'role': 'viewer'}
        handler = Harness(self.runtime, '/analysis/flaky-test', {})
        handler.do_POST(); self.assertEqual(handler.response[0], 403)

    def test_unknown_fields_bad_type_cross_origin_and_payload(self):
        handler = Harness(self.runtime, '/analysis/failure-excerpt', {'log': 'error', 'run_shell': 'bad'})
        handler.do_POST(); self.assertEqual(handler.response[0], 400)
        handler = Harness(self.runtime, '/analysis/failure-excerpt', {'log': 5})
        handler.do_POST(); self.assertEqual(handler.response[0], 400)
        handler = Harness(self.runtime, '/analysis/failure-excerpt', {'log': 'error'})
        handler.headers['Origin'] = 'https://untrusted.example.invalid'
        handler.do_POST(); self.assertEqual(handler.response[0], 403)
        handler = Harness(self.runtime, '/analysis/failure-excerpt', {'log': 'error'})
        handler.headers.replace_header('Content-Length', '20001')
        handler.do_POST(); self.assertEqual(handler.response[0], 413)

    def test_secret_input_refused(self):
        handler = Harness(self.runtime, '/analysis/failure-excerpt', {'log': 'password=UNIT_SECRET'})
        handler.do_POST(); self.assertEqual(handler.response[0], 400)
        self.assertTrue(self.runtime.queue.empty())

    def test_queue_full_and_other_routes_delegated(self):
        self.runtime.queue.put('a'); self.runtime.queue.put('b')
        handler = Harness(self.runtime, '/analysis/failure-excerpt', {'log': 'error'})
        handler.do_POST(); self.assertEqual(handler.response[0], 429)
        handler = Harness(self.runtime, '/api/agent-run', {})
        handler.do_POST(); self.assertTrue(handler.delegated)

    def test_cancel_and_outside_coverage_path_no_read(self):
        key = self.runtime.submit_hybrid_analysis('unit', 'change-coverage',
                                                 {'base': 'HEAD', 'head': 'HEAD', 'coverage_path': '../outside.json'})
        result = execute_hybrid_analysis(self.runtime, key, self.runtime.store.job(key)['input'], lambda: True)
        self.assertEqual(result['status'], 'needs_data')
        self.assertEqual(self.runtime.store.job(key)['state'], 'cancelled')

    def test_ui_has_safe_dom_and_all_labels(self):
        source = Path('hybrid_analyzers/dashboard.js').read_text(encoding='utf-8')
        self.assertNotIn('innerHTML', source)
        for text in ('Suggestion de passage', 'hypothèses non confirmées', 'Explication IA', 'Règles automatiques'):
            self.assertIn(text, source)

    @unittest.skipUnless(shutil.which('node'), 'Node missing; browser renderer not checked')
    def test_renderer_executes_offline_with_dom_fixture(self):
        # A DOM UNIT fixture, not a real browser end-to-end test.
        harness = '''
global.window = {};
class Element {
 constructor(tag) { this.tag=tag; this.children=[]; this.textContent=''; }
 append(...children) { this.children.push(...children); }
 replaceChildren() { this.children=[]; }
 setAttribute() {} scrollIntoView() {}
}
global.document = {createElement: tag=>new Element(tag), getElementById:()=>null, readyState:'complete'};
'''
        source = Path('hybrid_analyzers/dashboard.js').read_text(encoding='utf-8')
        checks = '''
const target = new Element('div');
window.HybridAnalysisUI.render(target, {analyzer:'1.01',status:'ok',validation:{source:'rules'},
 facts:{candidates:[{start_line:1,end_line:1,score:0.2,excerpt:'<script>untrusted</script>'}]},
 analysis:{summary:'fixture'}, evidence_ids:['LOG-001']});
if (!target.children.some(n=>n.tag==='mark' && n.textContent==='<script>untrusted</script>')) throw Error('unsafe excerpt');
if (!target.children.some(n=>n.textContent==='Règles automatiques')) throw Error('missing badge');
console.log('DOM unit render passed');
'''
        run = subprocess.run(['node'], input=harness + source + checks, capture_output=True,
                             text=True, encoding='utf-8', timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr)


if __name__ == '__main__':
    unittest.main()
