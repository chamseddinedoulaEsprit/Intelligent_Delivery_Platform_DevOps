"""Optional standalone FastAPI application. No import-time installation/startup."""
import hmac
import os
from .service import ENDPOINTS, analyze


def create_app():
    from fastapi import FastAPI, Request
    from fastapi.responses import JSONResponse, HTMLResponse
    token = os.environ.get('IDP_PROTOTYPE_API_TOKEN', '')
    if len(token) < 32:
        raise RuntimeError('IDP_PROTOTYPE_API_TOKEN_required_min_32_characters')
    app = FastAPI(title='IDP seven advisory prototypes', docs_url=None, redoc_url=None)

    @app.middleware('http')
    async def authentication(request, call_next):
        if request.method == 'GET' and request.url.path == '/':
            return await call_next(request)  # Public empty shell, no observations or token.
        supplied = request.headers.get('authorization', '')
        if not hmac.compare_digest(supplied, 'Bearer ' + token):
            return JSONResponse({'error': 'Authentication required'}, status_code=401)
        if request.headers.get('origin') and request.headers['origin'] != str(request.base_url).rstrip('/'):
            return JSONResponse({'error': 'Cross-origin request denied'}, status_code=403)
        try:
            length = int(request.headers.get('content-length', '0'))
        except ValueError:
            return JSONResponse({'error': 'Invalid content length'}, status_code=400)
        if request.headers.get('transfer-encoding') or not 0 <= length <= 2_000_000:
            return JSONResponse({'error': 'Payload limit'}, status_code=413)
        return await call_next(request)

    @app.get('/', response_class=HTMLResponse)
    def dashboard():
        from pathlib import Path
        return (Path(__file__).parent / 'dashboard.html').read_text(encoding='utf-8')

    for endpoint, idea in ENDPOINTS.items():
        def make_handler(identifier):
            def handler(inputs: dict):
                return analyze(identifier, inputs)
            return handler
        app.add_api_route('/' + endpoint, make_handler(idea), methods=['POST'])
    return app
