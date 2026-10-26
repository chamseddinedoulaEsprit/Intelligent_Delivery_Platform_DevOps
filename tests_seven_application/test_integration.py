"""Offline application tests; preview the approved patch without editing sources."""
import ast
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import shutil
import tempfile
import types
import unittest
from unittest.mock import patch

from pipeline_prototypes.application_extension import ROUTES, ASSET, handle_post, handle_asset, submit, execute
from tests_hybrid.test_api_ui import Harness, Runtime as UnitRuntime


def proposed_server():
    """Compile patch in memory while approval is pending; actual source afterwards."""
    text = Path('model_workflow/server.py').read_text(encoding='utf-8')
    if 'return seven_post(self)' not in text:
        rows = Path('artifacts/seven-prototypes-integration-20261013/integration-proposee.diff').read_text(encoding='utf-8').splitlines(True)
        start = next(i for i, line in enumerate(rows) if line == '--- a/model_workflow/server.py\n')
        rows = rows[start + 2:]; source = text.splitlines(True); output = []; cursor = 0; i = 0
        while i < len(rows) and not rows[i].startswith('--- a/'):
            if not rows[i].startswith('@@'): i += 1; continue
            position = int(re.match(r'@@ -(\d+)', rows[i])[1]) - 1
            output += source[cursor:position]; cursor = position; i += 1
            while i < len(rows) and not rows[i].startswith(('@@', '--- a/')):
                line = rows[i]; i += 1
                if line.startswith((' ', '-')):
                    if source[cursor] != line[1:]: raise AssertionError('patch/source mismatch')
                    cursor += 1
                if line.startswith((' ', '+')): output.append(line[1:])
        text = ''.join(output + source[cursor:])
    namespace = {'__name__': 'model_workflow._seven_preview', '__package__': 'model_workflow'}
    exec(compile(text, 'proposed-model-workflow-server', 'exec'), namespace)
    return namespace


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.runtime = UnitRuntime(self.tmp.name)
        for target in ('requests.sessions.Session.request', 'urllib.request.urlopen', 'cicd_critical_path.github.urlopen'):
            p = patch(target, side_effect=AssertionError('network forbidden')); p.start(); self.addCleanup(p.stop)

    def test_seven_routes_and_aliases_submit_and_use_actual_worker_logic(self):
        namespace = proposed_server(); Handler = namespace['Handler']; Runtime = namespace['Runtime']
        class HandlerHarness(Handler):
            __init__ = Harness.__init__
            sendj = Harness.sendj
        for path, (kind, idea) in ROUTES.items():
            with self.subTest(path=path):
                handler = HandlerHarness(self.runtime, path, {})
                with patch.dict('os.environ', {'LLM_MODEL': ''}):
                    handler.do_POST()
                    self.assertEqual(handler.response[0], 202)
                    key = handler.response[1]['job_id']
                    self.assertEqual(self.runtime.store.job(key)['input']['_seven_prototype'], kind)
                    self.runtime.queue.put_nowait(None)
                    Runtime.work(self.runtime)
                job = self.runtime.store.job(key)
                self.assertEqual(job['state'], 'completed')
                self.assertEqual(job['result']['analyzer'], idea)
                self.assertIn(job['result']['status'], ('needs_data', 'error'))
                self.assertFalse(job['result']['authorizes_execution'])

    def test_auth_origin_payload_and_sensitive_input_reuse_existing_guard(self):
        handler = Harness(self.runtime, '/analysis/detect-config-drift', {}, token='bad')
        handle_post(handler); self.assertEqual(handler.response[0], 401)
        handler = Harness(self.runtime, '/evaluate-action', {})
        handler.headers['Origin'] = 'https://untrusted.invalid'
        handle_post(handler); self.assertEqual(handler.response[0], 403)
        handler = Harness(self.runtime, '/root-cause-analysis', {'observations': [{'text': 'password=UNIT_NOT_REAL'}]})
        handle_post(handler); self.assertEqual(handler.response[0], 400)
        handler = Harness(self.runtime, '/predict-pipeline-failure', {'model_path': 'untrusted.pkl'})
        handle_post(handler); self.assertEqual(handler.response[0], 400)
        handler = Harness(self.runtime, '/predict-pipeline-failure', {})
        handler.headers.replace_header('Content-Length', '3000000')
        handle_post(handler); self.assertEqual(handler.response[0], 413)
        self.assertTrue(self.runtime.queue.empty())

    def test_adapter_does_not_modify_handler_path_or_runtime(self):
        handler = Harness(self.runtime, '/analysis/evaluate-action', {})
        original_server = handler.server
        handle_post(handler)
        self.assertEqual(handler.path, '/analysis/evaluate-action')
        self.assertIs(handler.server, original_server)
        self.assertEqual(handler.response[0], 202)

    def test_cancelled_job_never_invokes_any_model_or_external_api(self):
        key = submit(self.runtime, 'unit', 'predict-pipeline-failure', {'files_changed': 5})
        with patch('pipeline_prototypes.application_extension.analyze', side_effect=AssertionError('cancel must not analyze')):
            output = execute(self.runtime, key, self.runtime.store.job(key)['input'], lambda: True)
        self.assertEqual(self.runtime.store.job(key)['state'], 'cancelled')
        self.assertEqual(output['status'], 'needs_data')

    def test_new_asset_and_old_hybrid_dispatch_are_both_present(self):
        namespace = proposed_server(); handler_class = namespace['Handler']
        class HandlerHarness(handler_class):
            __init__ = Harness.__init__
            sendj = Harness.sendj
            def send_response(self, status): self.status_code = status
            def send_header(self, *args): pass
            def end_headers(self): pass
        for path, source in [(ASSET, 'pipeline_prototypes/application_dashboard.js'),
                             ('/analysis/assets/hybrid-dashboard.js', 'hybrid_analyzers/dashboard.js')]:
            handler = HandlerHarness(self.runtime, path, {})
            handler.wfile = BytesIO(); handler.do_GET()
            self.assertEqual(handler.status_code, 200)
            self.assertEqual(handler.wfile.getvalue(), Path(source).read_bytes())

    @unittest.skipUnless(shutil.which('node'), 'Node not installed')
    def test_ui_executes_with_offline_dom_and_missing_scores_stay_unknown(self):
        script = Path('pipeline_prototypes/application_dashboard.js').read_text(encoding='utf-8')
        self.assertNotIn('innerHTML', script); self.assertNotIn('localStorage', script)
        fixture = '''global.window={}; class E {constructor(t){this.tag=t;this.children=[];this.textContent='';} append(...c){this.children.push(...c);} replaceChildren(){this.children=[];} setAttribute(){} scrollIntoView(){}} global.document={createElement:t=>new E(t),getElementById:()=>null,readyState:'complete'};'''
        checks = '''const t=new E('div');window.SevenPrototypeUI.render(t,{analyzer:'4.02',status:'needs_data',validation:{source:'rules'},facts:{downstream_failure_probability:null},evidence_ids:[]},{pipeline_graph:{nodes:{a:{state:'failed'},b:{state:'pending'}},edges:[['a','b']]}});if(!t.children.some(e=>e.textContent.includes('probabilités aval non estimées')))throw Error('invented risk');console.log('offline DOM passed');'''
        run = subprocess.run(['node'], input=fixture + script + checks, text=True, encoding='utf-8', capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr)


if __name__ == '__main__': unittest.main()
