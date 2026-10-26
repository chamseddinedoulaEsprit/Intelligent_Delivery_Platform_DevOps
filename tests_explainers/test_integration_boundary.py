from email.message import Message
import io
import json
from pathlib import Path
import queue
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from analysis_services.server_extension import AnalysisHandlerMixin, AnalysisRuntimeMixin, execute_analysis
from cicd_critical_path.github import GitHubClient, MissingData, RateLimited


class Store:
    def __init__(self): self.jobs = {}
    def create_job(self, key, owner, payload): self.jobs[key] = {'owner':owner,'input':payload}
    def update_job(self, key, **updates): self.jobs[key].update(updates)


class Runtime(AnalysisRuntimeMixin):
    def __init__(self, directory):
        from collections import Counter
        self.directory = Path(directory)
        self.shutting_down = False
        self.body_limit = 20000
        self.queue = queue.Queue(2)
        self.lock = threading.Lock()
        self.metrics = Counter()
        self.store = Store()


class Handler(AnalysisHandlerMixin):
    def __init__(self, runtime, body, account=None):
        self.path = '/analysis/critical-path'
        self.server = SimpleNamespace(runtime=runtime, server_port=8005)
        raw = json.dumps(body).encode()
        self.rfile = io.BytesIO(raw)
        self.headers = Message()
        self.headers['Content-Type'] = 'application/json'
        self.headers['Content-Length'] = str(len(raw))
        self.account = account
        self.responses = []
    def auth(self,write=False): return self.account
    def sendj(self,body,status=200): self.responses.append((status,body))


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.runtime = Runtime(self.tmp.name)

    def test_handler_uses_existing_queue_after_auth(self):
        handler = Handler(self.runtime,{'repo':'owner/repo','workflow':'ci.yml'}, {'name':'operator'})
        handler.do_POST()
        status, body = handler.responses[0]
        self.assertEqual(status,202)
        self.assertEqual(self.runtime.queue.get_nowait(),body['job_id'])
        self.assertEqual(self.runtime.store.jobs[body['job_id']]['owner'],'operator')

    def test_no_auth_no_submission(self):
        Handler(self.runtime,{'repo':'owner/repo','workflow':'ci.yml'}).do_POST()
        self.assertTrue(self.runtime.queue.empty())

    def test_cross_origin_denied(self):
        handler = Handler(self.runtime,{}, {'name':'operator'})
        handler.headers['Origin'] = 'https://untrusted.example'
        handler.do_POST()
        self.assertEqual(handler.responses[0][0],403)
        self.assertTrue(self.runtime.queue.empty())

    def test_cancelled_analysis_does_not_stay_running(self):
        self.runtime.store.create_job('test','owner',{})
        result = execute_analysis(self.runtime,'test',{'_analysis':'critical-path','data':{}}, lambda:True)
        self.assertEqual(result['status'],'needs_data')
        self.assertEqual(self.runtime.store.jobs['test']['state'],'cancelled')

    def test_coverage_path_confined(self):
        self.runtime.store.create_job('test','owner',{})
        result = execute_analysis(self.runtime,'test',{'_analysis':'change-coverage','data':{'coverage_path':'../outside.xml'}},lambda:False)
        self.assertEqual(result['status'],'error')
        self.assertEqual(self.runtime.store.jobs['test']['state'],'completed')

    def test_github_cache_verified_and_reused_offline(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def read(self): return b'{"jobs":[]}'
        client = GitHubClient(cache=Path(self.tmp.name)/'cache')
        with patch('cicd_critical_path.github.urlopen',return_value=Response()) as request:
            self.assertEqual(client.get('/repos/owner/repo/actions/runs'),{'jobs':[]})
            self.assertEqual(client.get('/repos/owner/repo/actions/runs'),{'jobs':[]})
            self.assertEqual(request.call_count,1)
        path = next((Path(self.tmp.name)/'cache').glob('*.json'))
        content = json.loads(path.read_text())
        content['response'] = {'tampered':True}
        path.write_text(json.dumps(content))
        with self.assertRaises(MissingData): client.get('/repos/owner/repo/actions/runs')

    def test_long_rate_limit_returns_needs_data_without_sleep(self):
        headers = Message()
        headers['Retry-After'] = '3600'
        error = HTTPError('https://api.github.com',429,'rate limit',headers,None)
        with patch('cicd_critical_path.github.urlopen',side_effect=error), patch('cicd_critical_path.github.time.sleep') as sleep:
            with self.assertRaises(RateLimited):
                GitHubClient(cache=Path(self.tmp.name)/'cache').get('/repos/owner/repo/actions/runs')
            sleep.assert_not_called()


if __name__ == '__main__': unittest.main()
