"""Seven advisory endpoints using the existing auth/body guards and durable queue.

No FastAPI dependency, parallel server, actuator, or global route mutation.
The request adapter reuses HybridHandlerMixin's parsing/auth/origin/size policy.
"""
import os
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
import uuid

from hybrid_analyzers.api_extension import HybridHandlerMixin
from platform_lab.store import clean
from .service import ENDPOINTS, analyze
from .common import result

ROUTES = {prefix + route: (route, idea) for prefix in ('/', '/analysis/') for route, idea in ENDPOINTS.items()}
ASSET = '/analysis/assets/seven-prototypes.js'
FIELDS = {
    '1.02': {'files_changed', 'commit_size', 'additions', 'deletions', 'num_parents', 'is_merge',
             'message_length', 'trigger_hour', 'trigger_weekday', 'previous_failure_rate',
             'previous_failures', 'previous_runs', 'previous_duration'},
    '2.01': {'decision_at', 'action', 'checks'},
    '2.02': {'decision_at', 'observations', 'hypotheses'},
    '2.08': {'decision_at', 'candidates', 'policy'},
    '3.03': {'manifest_type', 'manifest_text', 'packages', 'roots', 'dependencies', 'transitives_complete', 'missing'},
    '3.04': {'expected_config', 'current_config', 'reference_version', 'format', 'approved_changes', 'rules'},
    '4.02': {'decision_at', 'pipeline_graph'},
}


def submit(runtime, owner, kind, data):
    idea = ENDPOINTS[kind]
    if runtime.shutting_down:
        raise RuntimeError('service_stopping')
    if not isinstance(data, dict) or set(data) - FIELDS[idea]:
        raise ValueError('unknown_analysis_fields')
    if clean(data) != data:
        raise ValueError('sensitive_input_rejected')
    if idea == '3.03' and len(data.get('manifest_text', '')) > 500000:
        raise ValueError('manifest_too_large')
    with runtime.lock:
        if runtime.queue.full():
            raise RuntimeError('queue_full')
        key = uuid.uuid4().hex
        runtime.store.create_job(key, owner, {'_seven_prototype': kind, 'data': data})
        runtime.queue.put_nowait(key)
        runtime.metrics['jobs_submitted'] += 1
    return key


class _RuntimeAdapter:
    def __init__(self, runtime, kind):
        self._runtime, self._kind = runtime, kind

    def __getattr__(self, name):
        return getattr(self._runtime, name)

    def submit_hybrid_analysis(self, owner, unused_kind, data):
        return submit(self._runtime, owner, self._kind, data)


class _RequestAdapter:
    """Per-request facade, not a rewrite of the original request or globals."""
    path = '/analysis/failure-excerpt'

    def __init__(self, handler, kind):
        self._handler = handler
        self.server = SimpleNamespace(runtime=_RuntimeAdapter(handler.server.runtime, kind),
                                      server_port=handler.server.server_port)

    def __getattr__(self, name):
        return getattr(self._handler, name)


def handle_post(handler):
    kind, _ = ROUTES[urlsplit(handler.path).path]
    return HybridHandlerMixin.do_POST(_RequestAdapter(handler, kind))


def handle_asset(handler):
    raw = (Path(__file__).parent / 'application_dashboard.js').read_bytes()
    handler.send_response(200)
    handler.send_header('Content-Type', 'text/javascript; charset=utf-8')
    handler.send_header('Content-Length', str(len(raw)))
    handler.send_header('X-Content-Type-Options', 'nosniff')
    handler.end_headers()
    handler.wfile.write(raw)


def execute(runtime, key, payload, cancel):
    """Called only by the existing application worker, no action execution."""
    kind = payload['_seven_prototype']; idea = ENDPOINTS[kind]
    if cancel():
        output = result(idea, status='needs_data', missing=['cancelled_before_analysis'])
    else:
        client = None
        if idea == '2.02' and os.environ.get('LLM_MODEL'):
            from analysis_framework import FrameworkOllamaClient
            client = FrameworkOllamaClient(os.environ['LLM_MODEL'], timeout=float(os.environ.get('LLM_TIMEOUT_S', '120')))
        if idea == '1.02':
            from .portable_logistic import predict
            from .common import audit_result
            try:
                output = predict(payload['data'])
                audit_result(payload['data'], output, runtime.directory / 'seven-runs' / key)
            except Exception as exc:
                output = result(idea, status='error', analysis={'message': 'prediction_failed', 'error_type': type(exc).__name__})
        else:
            output = analyze(idea, payload['data'], client=client, out=runtime.directory / 'seven-runs' / key)
    runtime.store.update_job(key, state='cancelled' if cancel() else 'completed',
                             progress='Prototype consultatif terminé', result=output)
    return output
