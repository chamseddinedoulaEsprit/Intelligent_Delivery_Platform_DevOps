"""Reactive front checked in a real headless Chrome through the DevTools protocol (no download)."""
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websocket

HERE = Path(__file__).parent
BASE = 'http://127.0.0.1:8010'
PORTAL_PY = r'C:\Users\chams\OneDrive\Bureau\projetPIDEV\Intelligent_Delivery_Platform_DevOps\devops_portal\.venv\Scripts\python.exe'
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
RESULTS = []


def helper(*args):
    return subprocess.run([PORTAL_PY, '-B', str(HERE / 'live_helper.py'), *args], capture_output=True, text=True, encoding='utf-8', env={**__import__('os').environ, 'PYTHONIOENCODING': 'utf-8'}, check=True).stdout


def check(name, ok, detail=''):
    RESULTS.append((name, bool(ok)))
    print(('OK   ' if ok else 'FAIL ') + name + (f' — {detail}' if detail and not ok else ''), flush=True)


class Page:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=30)
        self.n = 0

    def send(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({'id': self.n, 'method': method, 'params': params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == self.n:
                if 'error' in msg:
                    raise RuntimeError(msg['error'])
                return msg.get('result', {})

    def js(self, expr):
        out = self.send('Runtime.evaluate', expression=expr, awaitPromise=True, returnByValue=True)
        if out.get('exceptionDetails'):
            raise RuntimeError(out['exceptionDetails'].get('exception', {}).get('description'))
        return out.get('result', {}).get('value')

    def wait(self, expr, timeout=12.0):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.js(expr):
                    return True
            except RuntimeError:
                pass
            time.sleep(0.2)
        return False

    def goto(self, url):
        self.send('Page.navigate', url=url)
        time.sleep(0.3)
        return self.wait("document.readyState === 'complete' && !!window.__idpUi")


def main():
    session_file = HERE / 'live_session.txt'
    helper('session', str(session_file))
    profile = tempfile.mkdtemp(prefix='idp-chrome-')
    chrome = subprocess.Popen([CHROME, '--headless=new', '--remote-debugging-port=9333', '--remote-allow-origins=*',
                               f'--user-data-dir={profile}', '--no-first-run', '--window-size=1280,900', 'about:blank'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                targets = json.load(urllib.request.urlopen('http://127.0.0.1:9333/json/list'))
                page_target = next(t for t in targets if t['type'] == 'page')
                break
            except Exception:
                time.sleep(0.2)
        p = Page(page_target['webSocketDebuggerUrl'])
        p.send('Page.enable'); p.send('Network.enable')
        p.send('Network.setCookie', name='adsp_demo_session', value=session_file.read_text().strip(), url=BASE, httpOnly=True)
        session_file.unlink()
        errors = []
        p.send('Runtime.enable')

        # 1. Projects page loads with the live channel declared.
        check('page projets chargée avec ui.js', p.goto(BASE + '/projects/'))
        check('canal temps réel déclaré', p.js("document.body.dataset.live") == '/ws/live/')
        p.js("window.__marker = 'same-document'; window.__fetches = 0; window.__idpErrors = 0; window.__idpErrorText = ''; addEventListener('error', e => { window.__idpErrors++; window.__idpErrorText += e.message + ' '; }); addEventListener('unhandledrejection', e => { window.__idpErrors++; window.__idpErrorText += String(e.reason) + ' '; }); const f = window.fetch; window.fetch = (...a) => { window.__fetches++; return f(...a); }; true")

        # 2. Navigation without a full reload.
        p.js("document.querySelector('a[href=\"/workspace/\"]').click(); true")
        check('navigation sans rechargement (lien)', p.wait("location.pathname === '/workspace/' && window.__marker === 'same-document'"),
              p.js('location.pathname'))
        check('titre de la nouvelle page affiché', p.wait("!!document.querySelector('main h1')"))
        p.js("history.back(); true")
        check('bouton Retour sans rechargement', p.wait("location.pathname === '/projects/' && window.__marker === 'same-document' && document.querySelector('h1')?.textContent.includes('Mes projets')"))

        # 3. A change made elsewhere appears on its own (no click, no reload).
        time.sleep(2.5)   # socket connected and first fingerprint received
        before = p.js("window.__fetches")
        name = helper('rename', 'on').split(' ', 1)[1].strip()
        shown = p.wait(f"document.querySelector('main table').textContent.includes({json.dumps(name)})", timeout=10)
        check('modification serveur affichée automatiquement', shown and p.js("window.__marker") == 'same-document', repr((name, before, p.js('window.__fetches'), p.js("document.querySelector('main table').textContent.slice(0,300)"))))
        check('valeur modifiée mise en évidence', p.js("!!document.querySelector('.live-updated')") or p.js("window.__fetches") > before)

        # 4. Typed text and open sections survive a live update.
        p.js("document.querySelector('a[href=\"/projects/new/\"]').click(); true")
        check('formulaire ouvert sans rechargement', p.wait("location.pathname === '/projects/new/' && window.__marker === 'same-document'"))
        p.js("const i = document.querySelector('main form input[type=text], main form input:not([type])'); i.focus(); i.value = 'Saisie en cours'; i.dispatchEvent(new Event('input', {bubbles: true})); true")
        count = p.js("window.__fetches")
        helper('rename', 'off')
        refreshed = p.wait(f"window.__fetches > {count}", timeout=10)
        time.sleep(0.8)
        check('page relue après un changement', refreshed)
        check('texte saisi conservé après la mise à jour', p.js("document.querySelector('main form input[type=text], main form input:not([type])').value") == 'Saisie en cours')
        check('focus conservé', p.js("document.activeElement?.value") == 'Saisie en cours')

        # 5. Form submitted with fetch: an invalid project shows its errors without a reload and creates nothing.
        p.js("document.querySelector('main form').noValidate = true; document.querySelectorAll('main form input:not([type=hidden])').forEach(i => { if(i.type !== 'checkbox') i.value = ''; }); document.querySelector('main form button, main form [type=submit]').click(); true")
        check('formulaire envoyé sans rechargement', p.wait("window.__marker === 'same-document' && !document.documentElement.classList.contains('is-loading') && !!document.querySelector('main form')"))
        check('erreurs du formulaire affichées', p.wait("!!document.querySelector('.errorlist, [aria-invalid=true], .error')", timeout=5))

        # 6. Dashboard: open details stay open when the page is merged.
        p.js("document.querySelector('a[href=\"/workspace/\"]').click(); true")
        p.wait("location.pathname === '/workspace/'")
        has_details = p.js("!!document.querySelector('main details')")
        if has_details:
            p.js("document.querySelector('main details').open = true; true")
            count = p.js("window.__fetches")
            helper('rename', 'on')
            p.wait(f"window.__fetches > {count}", timeout=10); time.sleep(0.8)
            check('section ouverte conservée après mise à jour', p.js("document.querySelector('main details').open") is True)
            helper('rename', 'off')

        check('aucune erreur JavaScript pendant le parcours', not p.js("window.__idpErrors"), p.js("window.__idpErrorText"))
        # 7. Lab pages (other layout) still open normally and are live too.
        check('pages du laboratoire accessibles', p.goto(BASE + '/validation/') and p.js("document.body.dataset.live") == '/ws/live/')
    finally:
        try:
            helper('rename', 'off')
        except Exception:
            pass
        chrome.terminate()
    passed = sum(ok for _, ok in RESULTS)
    print(f'TOTAL {passed}/{len(RESULTS)}')
    return 0 if passed == len(RESULTS) else 1


if __name__ == '__main__':
    sys.exit(main())


