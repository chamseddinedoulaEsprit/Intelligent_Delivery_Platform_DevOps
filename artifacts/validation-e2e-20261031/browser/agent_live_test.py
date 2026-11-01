"""Agent page in a real headless Chrome: ONE click on "Autoriser", then no other click.

Regressions covered (31/10/2026):
- the merged page kept the "being sent" mark and ignored the next automatic continuation;
- results arriving after the authorization did not change the live fingerprint, so the page was never told.
Creates its own failed simulation run and plan (demo plans are not consumed). The backend token is read
from auth.json in this process, typed into the real form and never printed.
"""
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import live_browser_test as t

ROOT = Path(r'C:\Users\chams\OneDrive\Bureau\projetPIDEV\Intelligent_Delivery_Platform_DevOps')
ERROR_LOG = ROOT / 'artifacts/adsp-prototype-validation-final/demo/devops_portal/runtime/portal-errors.log'


def operator_token():
    accounts = json.loads((ROOT / 'lab/results/hardened-service/auth.json').read_text(encoding='utf-8'))['accounts']
    for role in ('operator', 'admin'):
        for account in accounts:
            if account.get('role') == role and account.get('token'):
                return account['token']
    raise RuntimeError('no operator account in auth.json')


def helper(*args):
    out = subprocess.run([t.PORTAL_PY, '-B', str(t.HERE / 'live_helper.py'), *args], capture_output=True, text=True,
                         encoding='utf-8', env={**__import__('os').environ, 'PYTHONIOENCODING': 'utf-8'})
    if out.returncode:
        raise RuntimeError('live_helper ' + args[0] + ' : ' + out.stderr[-1500:])
    return out.stdout


def main():
    errors_before = ERROR_LOG.stat().st_size if ERROR_LOG.exists() else 0
    run_id, run_status, inv = helper('agent-plan').split()
    t.check('pipeline en échec préparé (simulation)', run_status == 'FAILED', run_status)
    session_file = t.HERE / 'agent_session.txt'
    t.helper('session', str(session_file))
    chrome = subprocess.Popen([t.CHROME, '--headless=new', '--remote-debugging-port=9339', '--remote-allow-origins=*',
                               f'--user-data-dir={tempfile.mkdtemp()}', '--no-first-run', 'about:blank'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                target = next(x for x in json.load(urllib.request.urlopen('http://127.0.0.1:9339/json/list')) if x['type'] == 'page'); break
            except Exception:
                time.sleep(0.2)
        p = t.Page(target['webSocketDebuggerUrl']); p.send('Page.enable'); p.send('Network.enable')
        p.send('Network.setCookie', name='adsp_demo_session', value=session_file.read_text().strip(), url=t.BASE, httpOnly=True)
        session_file.unlink()
        p.ws.settimeout(120)
        p.goto(t.BASE + '/')
        p.js("(() => { const f = document.querySelector('input[name=action][value=backend_connect]')?.form; f.querySelector('[name=token]').value = %s; f.querySelector('button').click(); return true; })()" % json.dumps(operator_token()))
        t.check('jeton backend associé par le formulaire', p.wait("document.body.innerText.includes('Un jeton est associé à cette session')", 20))
        t.check('page Agent : autorisation demandée', p.goto(t.BASE + f'/investigations/{inv}/agent/')
                and p.js("!!document.querySelector('form[action$=\"/agent/authorize/\"]')"))
        p.js("window.__posts = []; window.__marker = 1; const f = window.fetch; window.fetch = (...a) => { if(((a[1]||{}).method || 'GET') !== 'GET') window.__posts.push(String(a[0]).replace(location.origin, '')); return f(...a); }; window.confirm = () => true; true")
        p.js("document.querySelector('form[action$=\"/agent/authorize/\"] button').click(); true")
        server_error, done = False, False
        end = time.time() + 300
        while time.time() < end and not done:
            time.sleep(3)
            state = p.js("({text: document.body.innerText, done: document.body.innerText.includes('Cette orchestration est terminée')})")
            server_error = server_error or 'Server Error' in state['text']
            done = state['done']
        posts = p.js('window.__posts') or []
        t.check('aucune « Server Error (500) » affichée', not server_error)
        t.check('Agent terminé sans autre clic', done)
        t.check('page jamais rechargée entièrement', p.js('window.__marker') == 1)
        t.check('une seule action humaine : Autoriser', sum('/authorize/' in x for x in posts) == 1, posts)
        t.check('relance automatique par la page', any('/agent/refresh/' in x for x in posts), posts)
        state = json.loads(helper('agent-state', inv))
        t.check('statut final hors délai dépassé', state['status'] != 'TIMED_OUT', state)
        t.check('toutes les analyses déléguées examinées', all(s in ('SUCCEEDED', 'BLOCKED', 'FAILED') for _, s in state['steps']), state['steps'])
        t.check('réponse finale produite', state['final'], state)
        t.check('aucune autorisation d’exécution', state['authorizes_execution'] is False)
    finally:
        chrome.terminate()
    grown = (ERROR_LOG.stat().st_size if ERROR_LOG.exists() else 0) > errors_before
    t.check('journal des erreurs serveur inchangé', not grown, ERROR_LOG if grown else '')
    passed = sum(ok for _, ok in t.RESULTS)
    print(f'TOTAL {passed}/{len(t.RESULTS)}')
    return 0 if passed == len(t.RESULTS) else 1


if __name__ == '__main__':
    sys.exit(main())
