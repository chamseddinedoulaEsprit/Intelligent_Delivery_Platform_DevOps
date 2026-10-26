from pathlib import Path

ASSET = '/analysis/assets/selected-dashboard.js'


def serve_script(handler):
    raw = (Path(__file__).parent / 'selected_dashboard.js').read_bytes()
    handler.send_response(200)
    handler.send_header('Content-Type', 'text/javascript; charset=utf-8')
    handler.send_header('Content-Length', str(len(raw)))
    handler.send_header('X-Content-Type-Options', 'nosniff')
    handler.end_headers()
    handler.wfile.write(raw)
