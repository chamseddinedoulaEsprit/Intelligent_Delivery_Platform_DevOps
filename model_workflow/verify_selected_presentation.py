"""Read-only live HTTP checks; credentials never leave this process."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from model_workflow.selected_portfolio import SELECTED


def main():
    origin = 'http://127.0.0.1:8005'
    auth = json.loads(Path('lab/results/hardened-service/auth.json').read_text())
    token = next(a['token'] for a in auth['accounts'] if a['role'] in ('operator', 'admin'))
    with urlopen(origin, timeout=30) as response:
        html = response.read()
    assert b'/analysis/assets/selected-dashboard.js' in html
    assert '31 modèles' not in html.decode('utf-8')
    with urlopen(origin + '/analysis/assets/selected-dashboard.js', timeout=30) as response:
        script = response.read()
    assert script == Path('model_workflow/selected_dashboard.js').read_bytes()
    request = Request(origin + '/api/agents', headers={'Authorization': 'Bearer ' + token})
    with urlopen(request, timeout=30) as response:
        rows = json.load(response)
    assert sorted(r['id'] for r in rows) == list(SELECTED)
    assert all(len(r['scenarios']) == 3 for r in rows)
    output = {'url': origin, 'selected_ids': [r['id'] for r in rows], 'ideas': len(rows),
              'scenarios': sum(len(r['scenarios']) for r in rows), 'authenticated_catalog_verified': True,
              'page_sha256': hashlib.sha256(html).hexdigest(), 'script_sha256': hashlib.sha256(script).hexdigest(),
              'model_calls_performed': 0, 'browser_visual_check_performed': False}
    Path('artifacts/selected-presentation-20261013/live-http-verification.json').write_text(json.dumps(output, indent=2), encoding='utf-8')
    print(json.dumps(output))


if __name__ == '__main__':
    main()
