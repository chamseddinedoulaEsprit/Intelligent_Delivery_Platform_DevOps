"""Opt-in mixins for the existing authenticated server and its durable queue.

Not registered until the separately supplied integration diff is approved.
"""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
import uuid

from .explanations import failure


class AnalysisRuntimeMixin:
    def submit_analysis(self, owner, kind, data):
        if self.shutting_down:
            raise RuntimeError('Service stopping')
        if not isinstance(data, dict):
            raise ValueError('JSON object required')
        expected = {'critical-path': {'repo','workflow','runs'}, 'change-coverage': {'base','head','coverage_path'}}[kind]
        if set(data) - expected:
            raise ValueError('Unknown analysis fields')
        required = expected - ({'runs'} if kind == 'critical-path' else set())
        if not required <= data.keys():
            raise ValueError('Missing analysis fields')
        with self.lock:
            if self.queue.full():
                raise RuntimeError('Queue full')
            key = uuid.uuid4().hex
            self.store.create_job(key, owner, {'_analysis': kind, 'data': data})
            self.queue.put_nowait(key)
            self.metrics['jobs_submitted'] += 1
        return key


def execute_analysis(runtime, key, payload, cancel):
    """Called by the EXISTING worker; no additional executor or queue."""
    from cicd_critical_path import analyze_critical_path
    from change_coverage import analyze_change_coverage
    data = payload['data']
    output = runtime.directory / 'analysis-runs' / key
    if cancel():
        result = failure('needs_data', 'Cancelled before analysis')
        runtime.store.update_job(key, state='cancelled', progress='Analysis cancelled', result=result)
        return result
    if payload['_analysis'] == 'critical-path':
        result = analyze_critical_path(data['repo'], data['workflow'], data.get('runs',10), out=output)
    else:
        root = Path(os.environ.get('IDP_ANALYSIS_REPO', '.')).resolve()
        coverage = (root / data['coverage_path']).resolve()
        if not coverage.is_relative_to(root):
            result = failure('error', 'Coverage report must be inside the configured repository')
        else:
            result = analyze_change_coverage(data['base'],data['head'],coverage,repo=root,out=output)
    runtime.store.update_job(key, state='cancelled' if cancel() else 'completed',
                             progress='Analysis finished', result=result)
    return result


class AnalysisHandlerMixin:
    def do_GET(self):
        if urlsplit(self.path).path == '/analysis/assets/dashboard.js':
            raw = (Path(__file__).parent / 'dashboard.js').read_bytes()
            self.send_response(200)
            self.send_header('Content-Type','text/javascript; charset=utf-8')
            self.send_header('Content-Length',str(len(raw)))
            self.send_header('X-Content-Type-Options','nosniff')
            self.end_headers()
            self.wfile.write(raw)
            return
        return super().do_GET()

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in ('/analysis/critical-path','/analysis/change-coverage'):
            return super().do_POST()
        account = self.auth(write=True)
        if not account:
            return
        runtime = self.server.runtime
        try:
            origin = self.headers.get('Origin')
            if origin and origin not in (f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'):
                return self.sendj({'error':'Cross-origin request denied'},403)
            if self.headers.get_content_type() != 'application/json':
                return self.sendj({'error':'JSON content type required'},415)
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= runtime.body_limit or self.headers.get('Transfer-Encoding'):
                return self.sendj({'error':'Payload limit or unsupported transfer encoding'},413)
            from explainer_core.llm_client import parse_object
            from platform_lab.store import clean
            body = parse_object(self.rfile.read(size).decode())
            if clean(body) != body:
                return self.sendj({'error':'Sensitive input is not accepted'},400)
            key = runtime.submit_analysis(account['name'],path.rsplit('/',1)[-1],body)
            return self.sendj({'job_id':key},202)
        except RuntimeError:
            return self.sendj({'error':'Analysis queue unavailable'},429)
        except Exception:
            return self.sendj({'error':'Invalid analysis request'},400)
