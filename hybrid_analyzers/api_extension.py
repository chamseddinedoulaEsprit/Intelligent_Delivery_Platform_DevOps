"""Opt-in integration into the existing durable authenticated worker."""
import os
from pathlib import Path
from urllib.parse import urlsplit
import uuid
from explainer_core.llm_client import parse_object
from platform_lab.store import clean
from .service import analyze

ROUTES = {'critical-path': '4.09', 'change-coverage': '3.06',
          'failure-excerpt': '1.01', 'flaky-test': '1.04'}
FIELDS = {'critical-path': ({'repo', 'workflow'}, {'runs'}),
          'change-coverage': ({'base', 'head', 'coverage_path'}, {'excludes'}),
          'failure-excerpt': ({'log'}, {'top_k', 'job_context', 'decision_at', 'observed_logs'}),
          'flaky-test': ({'decision_at', 'test_attempts'}, {'synthetic'})}


class HybridRuntimeMixin:
    def submit_hybrid_analysis(self, owner, kind, data):
        if self.shutting_down:
            raise RuntimeError('service_stopping')
        required, optional = FIELDS[kind]
        if not isinstance(data, dict) or not required <= data.keys() or set(data) - required - optional:
            raise ValueError('invalid_analysis_fields')
        if clean(data) != data:
            raise ValueError('sensitive_inputs_rejected')
        if kind == 'failure-excerpt' and (not isinstance(data['log'], str) or len(data['log']) > 12000):
            raise ValueError('log_budget_or_type')
        if kind == 'flaky-test' and (not isinstance(data['test_attempts'], list) or len(data['test_attempts']) > 10000):
            raise ValueError('rerun_budget_or_type')
        if kind == 'critical-path' and (type(data.get('runs', 10)) is not int or not 1 <= data.get('runs', 10) <= 10):
            raise ValueError('runs_1_to_10_required')
        with self.lock:
            if self.queue.full():
                raise RuntimeError('queue_full')
            key = uuid.uuid4().hex
            self.store.create_job(key, owner, {'_hybrid_analysis': kind, 'data': data})
            self.queue.put_nowait(key)
            self.metrics['jobs_submitted'] += 1
        return key


def execute_hybrid_analysis(runtime, key, payload, cancel):
    """Runs in existing worker; finite GitHub/git/LLM timeouts, cooperative cancel."""
    kind, inputs = payload['_hybrid_analysis'], dict(payload['data'])
    if kind == 'change-coverage':
        root = Path(os.environ.get('IDP_ANALYSIS_REPO', '.')).resolve()
        coverage = (root / inputs['coverage_path']).resolve()
        if not coverage.is_relative_to(root) or coverage.suffix not in ('.json', '.xml', '.info', '.lcov'):
            inputs = {}  # No arbitrary file reads outside configured repository.
        else:
            inputs.update(repo=str(root), coverage_path=str(coverage))
    if cancel():
        result = {'analyzer': ROUTES[kind], 'status': 'needs_data', 'facts': {},
                  'analysis': {'message': 'cancelled_before_analysis'}, 'evidence_ids': [],
                  'validation': {'source': 'rules', 'schema_ok': False, 'references_ok': False,
                                 'numbers_ok': False, 'attempts': 0},
                  'status_label': 'prototype', 'authorizes_execution': False}
    else:
        result = analyze(ROUTES[kind], inputs, out=runtime.directory / 'hybrid-runs' / key)
    runtime.store.update_job(key, state='cancelled' if cancel() else 'completed',
                             progress='Hybrid analysis finished', result=result)
    return result


class HybridHandlerMixin:
    def do_GET(self):
        if urlsplit(self.path).path == '/analysis/assets/hybrid-dashboard.js':
            raw = (Path(__file__).parent / 'dashboard.js').read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'text/javascript; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            self.wfile.write(raw)
            return
        return super().do_GET()

    def do_POST(self):
        path = urlsplit(self.path).path
        kind = path.removeprefix('/analysis/')
        if path != '/analysis/' + kind or kind not in ROUTES:
            return super().do_POST()
        account = self.auth(write=True)
        if not account:
            return
        runtime = self.server.runtime
        try:
            origin = self.headers.get('Origin')
            if origin and origin not in (f'http://127.0.0.1:{self.server.server_port}', f'http://localhost:{self.server.server_port}'):
                return self.sendj({'error': 'Cross-origin request denied'}, 403)
            if self.headers.get_content_type() != 'application/json':
                return self.sendj({'error': 'JSON content type required'}, 415)
            size = int(self.headers.get('Content-Length', '0'))
            if self.headers.get('Transfer-Encoding') or not 0 < size <= runtime.body_limit:
                return self.sendj({'error': 'Payload limit'}, 413)
            body = parse_object(self.rfile.read(size).decode('utf-8'))
            key = runtime.submit_hybrid_analysis(account['name'], kind, body)
            return self.sendj({'job_id': key}, 202)
        except RuntimeError:
            return self.sendj({'error': 'Analysis queue unavailable'}, 429)
        except Exception:
            return self.sendj({'error': 'Invalid analysis request'}, 400)
