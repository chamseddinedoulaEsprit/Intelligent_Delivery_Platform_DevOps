"""Offline API factory checks; real API tests run only if dependencies exist."""
import importlib.util
import os
from pathlib import Path
import types
import unittest
from unittest.mock import patch

from pipeline_prototypes.service import ENDPOINTS


class FactoryTests(unittest.TestCase):
    def test_all_routes_registered_and_missing_token_rejected_offline(self):
        from pipeline_prototypes.api import create_app
        class App:
            def __init__(self, **kwargs): self.routes = []; self.middleware_function = None
            def middleware(self, kind):
                def decorate(function): self.middleware_function = function; return function
                return decorate
            def get(self, path, **kwargs):
                def decorate(function): self.routes.append((path, function, ['GET'])); return function
                return decorate
            def add_api_route(self, path, function, methods): self.routes.append((path, function, methods))
        class Response:
            def __init__(self, value, status_code=200): self.value = value; self.status_code = status_code
        fake = types.ModuleType('fastapi'); fake.FastAPI = App; fake.Request = object
        responses = types.ModuleType('fastapi.responses'); responses.JSONResponse = Response; responses.HTMLResponse = str
        with patch.dict('sys.modules', {'fastapi': fake, 'fastapi.responses': responses}), patch.dict(os.environ, {'IDP_PROTOTYPE_API_TOKEN': ''}):
            with self.assertRaises(RuntimeError): create_app()
        with patch.dict('sys.modules', {'fastapi': fake, 'fastapi.responses': responses}), patch.dict(os.environ, {'IDP_PROTOTYPE_API_TOKEN': 'U' * 32}):
            app = create_app()
        self.assertEqual({r[0] for r in app.routes if r[2] == ['POST']}, {'/' + name for name in ENDPOINTS})

    def test_api_middleware_auth_payload_and_origin_offline(self):
        import asyncio
        from pipeline_prototypes.api import create_app
        class App:
            def __init__(self, **kwargs): pass
            def middleware(self, kind):
                def decorate(function): self.auth = function; return function
                return decorate
            def get(self, *args, **kwargs): return lambda f: f
            def add_api_route(self, *args, **kwargs): pass
        class Response:
            def __init__(self, value, status_code=200): self.status_code = status_code
        fake = types.ModuleType('fastapi'); fake.FastAPI = App; fake.Request = object
        responses = types.ModuleType('fastapi.responses'); responses.JSONResponse = Response; responses.HTMLResponse = str
        async def onward(request): return Response({}, 200)
        def request(headers=None, method='POST', path='/detect-config-drift'):
            return types.SimpleNamespace(method=method, url=types.SimpleNamespace(path=path),
                                         headers=headers or {}, base_url='http://127.0.0.1:8006/')
        with patch.dict('sys.modules', {'fastapi': fake, 'fastapi.responses': responses}), patch.dict(os.environ, {'IDP_PROTOTYPE_API_TOKEN': 'U' * 32}): app = create_app()
        self.assertEqual(asyncio.run(app.auth(request(), onward)).status_code, 401)
        self.assertEqual(asyncio.run(app.auth(request(method='GET', path='/'), onward)).status_code, 200)
        headers = {'authorization': 'Bearer ' + 'U' * 32, 'content-length': '2', 'origin': 'http://127.0.0.1:8006'}
        self.assertEqual(asyncio.run(app.auth(request(headers), onward)).status_code, 200)
        self.assertEqual(asyncio.run(app.auth(request({**headers, 'origin': 'https://other.invalid'}), onward)).status_code, 403)
        self.assertEqual(asyncio.run(app.auth(request({**headers, 'content-length': '3000000'}), onward)).status_code, 413)
        self.assertEqual(asyncio.run(app.auth(request({**headers, 'content-length': 'bad'}), onward)).status_code, 400)

    def test_dashboard_uses_no_html_from_observations(self):
        html = Path('pipeline_prototypes/dashboard.html').read_text(encoding='utf-8')
        self.assertNotIn('innerHTML', html)
        self.assertNotIn('localStorage', html)
        self.assertIn('non estimée', html)


if __name__ == '__main__': unittest.main()
