"""Pipeline and Agent pages in headless Chrome: real-time connection, merged updates, navigation."""
import json
import subprocess
import sys
import tempfile
import time
import urllib.request

import live_browser_test as t

def main():
    session_file = t.HERE / 'live_session.txt'
    t.helper('session', str(session_file))
    run_id, inv_id = t.helper('latest').split()
    profile = tempfile.mkdtemp(prefix='idp-chrome-')
    chrome = subprocess.Popen([t.CHROME, '--headless=new', '--remote-debugging-port=9334', '--remote-allow-origins=*',
                               f'--user-data-dir={profile}', '--no-first-run', 'about:blank'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                target = next(x for x in json.load(urllib.request.urlopen('http://127.0.0.1:9334/json/list')) if x['type'] == 'page'); break
            except Exception:
                time.sleep(0.2)
        p = t.Page(target['webSocketDebuggerUrl'])
        p.send('Page.enable')
        p.send('Network.setCookie', name='adsp_demo_session', value=session_file.read_text().strip(), url=t.BASE, httpOnly=True)
        session_file.unlink()
        for label, path in (('pipeline', f'/workspace/pipelines/{run_id}/'), ('Agent', f'/investigations/{inv_id}/agent/'), ('détail investigation', f'/investigations/{inv_id}/')):
            t.check(f'page {label} chargée', p.goto(t.BASE + path))
            p.js("window.__marker = 1; window.__errors = ''; addEventListener('error', e => window.__errors += e.message); addEventListener('unhandledrejection', e => window.__errors += String(e.reason)); true")
            if label == 'détail investigation':
                t.check('page détail suivie par le canal général', p.js("document.body.dataset.live") == '/ws/live/')
            else: t.check(f'page {label} connectée en temps réel', p.wait("(document.querySelector('[data-live-note]')?.textContent || '').includes('temps réel') || (document.querySelector('[data-live-note]')?.textContent || '').includes('à jour')"),
                    p.js("document.querySelector('[data-live-note]')?.textContent"))
            # Merge the same page again: open sections and the marker must survive, nothing duplicated.
            p.js("document.querySelectorAll('main details').forEach(d => d.open = true); true")
            opened = p.js("document.querySelectorAll('main details[open]').length")
            buttons = p.js("document.querySelectorAll('[data-js=copy]').length")
            # Force one live re-read through the same code path the socket uses.
            p.js("window.idpRefresh().then(() => true)")
            time.sleep(0.5)
            t.check(f'page {label} : page relue sans rechargement', p.js('window.__marker') == 1)
            t.check(f'page {label} : sections ouvertes conservées', p.js("document.querySelectorAll('main details[open]').length") == opened)
            t.check(f'page {label} : pas de doublon de boutons Copier', p.js("document.querySelectorAll('[data-js=copy]').length") == buttons)
            t.check(f'page {label} : aucune erreur JavaScript', not p.js('window.__errors'), p.js('window.__errors'))
        # Evidence link from the pipeline page opens without a reload, and Back returns to the pipeline.
        p.goto(t.BASE + f'/workspace/pipelines/{run_id}/')
        p.js("window.__marker = 2; true")
        has_proof = p.js("!!document.querySelector('a[href^=\"/workspace/evidence/\"]')")
        if has_proof:
            p.js("document.querySelector('a[href^=\"/workspace/evidence/\"]').click(); true")
            t.check('preuve ouverte sans rechargement', p.wait("location.pathname.startsWith('/workspace/evidence/') && window.__marker === 2"))
            p.js('history.back(); true')
            t.check('retour au pipeline sans rechargement', p.wait(f"location.pathname === '/workspace/pipelines/{run_id}/' && window.__marker === 2 && !!document.querySelector('#investigation')"))
            t.check('suivi temps réel relancé après retour', p.wait("(document.querySelector('[data-live-note]')?.textContent || '').includes('temps réel') || (document.querySelector('[data-live-note]')?.textContent || '').includes('à jour')"))
    finally:
        chrome.terminate()
    passed = sum(ok for _, ok in t.RESULTS)
    print(f'TOTAL {passed}/{len(t.RESULTS)}')
    return 0 if passed == len(t.RESULTS) else 1

if __name__ == '__main__':
    sys.exit(main())
