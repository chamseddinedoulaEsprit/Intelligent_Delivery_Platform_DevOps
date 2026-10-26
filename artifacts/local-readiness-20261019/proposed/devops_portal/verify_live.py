"""Authenticated local HTTP smoke test; secrets never enter output files."""
import json
import time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
ORIGIN = 'http://127.0.0.1:8006'

def main():
    auth = json.loads((ROOT.parent / 'lab/results/hardened-service/auth.json').read_text())
    token = next(a['token'] for a in auth['accounts'] if a['role'] in ('operator', 'admin'))
    session = requests.Session()
    session.trust_env = False
    def post(path, data):
        data = dict(data, csrfmiddlewaretoken=session.cookies['csrftoken'])
        response = session.post(ORIGIN + path, data=data, headers={'Referer': ORIGIN + '/'}, timeout=20)
        response.raise_for_status()
        return response
    page = session.get(ORIGIN, timeout=10)
    page.raise_for_status()
    post('/login/', {'token': token})
    source = sorted((ROOT / 'runtime/simulations').glob('*/ci-observations.json'))[-1]
    response = post('/plan/', {'stage': 'ci', 'mode': 'real', 'intent': 'Examiner le passage du log de cette regression de test mesuree dans un depot synthetique.', 'observations': source.read_text(encoding='utf-8')})
    path = response.url.removeprefix(ORIGIN)
    for _ in range(90):
        page = session.get(ORIGIN + path, timeout=10)
        if '/start/' in page.text:
            break
        time.sleep(2)
    else:
        raise RuntimeError('Planning not finished; inspect worker, existing run retained')
    post(path + 'start/', {})
    for _ in range(90):
        page = session.get(ORIGIN + path, timeout=10)
        if 'completed' in page.text and 'AssertionError' in page.text:
            break
        time.sleep(2)
    else:
        raise RuntimeError('Analysis not finished or expected excerpt absent; run retained')
    result = {'portal_url': ORIGIN, 'run_url': ORIGIN + path, 'authenticated_http': True, 'csrf_enabled': True, 'real_backend_job': True, 'measured_log_from_synthetic_git_repository': True, 'excerpt_rendered': True, 'browser_visual_verification': False}
    (ROOT / 'runtime/live-verification.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
