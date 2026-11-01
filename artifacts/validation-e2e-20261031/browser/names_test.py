"""Every page, as rendered in Chrome: no analysis number in the visible text (names only).

Technical blocks (raw JSON, logs, evidence bytes, code) and links are not text the user reads as
labels, so they are left out of the scan; they keep identifiers for traceability.
"""
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

import live_browser_test as t

IDS = r'(?<![\w.,])(1\.0[1247]|2\.0[1238]|3\.0[3-6]|4\.0[2349])(?![\w.,]?\d)'
VISIBLE_TEXT = """(() => {
  const body = document.querySelector('main').cloneNode(true);
  body.querySelectorAll('pre, code, textarea, script, .small-id, [data-js]').forEach(n => n.remove());
  body.querySelectorAll('details').forEach(d => d.open = true);
  return body.textContent;
})()"""


def main():
    session_file = t.HERE / 'live_session.txt'
    t.helper('session', str(session_file))
    run_id, inv_id = t.helper('latest').split()
    profile = tempfile.mkdtemp(prefix='idp-chrome-')
    chrome = subprocess.Popen([t.CHROME, '--headless=new', '--remote-debugging-port=9335', '--remote-allow-origins=*',
                               f'--user-data-dir={profile}', '--no-first-run', 'about:blank'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                target = next(x for x in json.load(urllib.request.urlopen('http://127.0.0.1:9335/json/list')) if x['type'] == 'page'); break
            except Exception:
                time.sleep(0.2)
        p = t.Page(target['webSocketDebuggerUrl'])
        p.send('Page.enable')
        p.send('Network.setCookie', name='adsp_demo_session', value=session_file.read_text().strip(), url=t.BASE, httpOnly=True)
        session_file.unlink()
        pages = ['/workspace/', f'/workspace/pipelines/{run_id}/', f'/investigations/{inv_id}/agent/', f'/investigations/{inv_id}/',
                 '/workspace/objectives/developer/', '/validation/real/', '/validation/architecture/', '/workspace/objectives/investigation/', '/workspace/objectives/security/',
                 '/workspace/objectives/delivery/', '/workspace/analytics/', '/projects/', '/ci/', '/',
                 '/validation/', '/validation/memory/', '/validation/models/']
        # Lab capability and trace pages, read from the lab dashboard links.
        p.goto(t.BASE + '/validation/')
        pages += p.js("[...new Set([...document.querySelectorAll('main a[href*=\"/idea/\"]')].map(a => new URL(a.href).pathname))].slice(0, 16)") or []
        p.goto(t.BASE + '/validation/memory/')
        pages += (p.js("[...document.querySelectorAll('main a[href*=\"/trace/\"]')].map(a => new URL(a.href).pathname)") or [])[:6]
        for path in pages:
            loaded = p.goto(t.BASE + path)
            text = p.js(VISIBLE_TEXT) or '' if loaded else ''
            found = sorted({m.group(0) + ' ← « ' + text[max(0, m.start() - 35):m.end() + 10].replace('\n', ' ') + ' »' for m in re.finditer(IDS, text)})
            t.check(f'{path} : noms seulement', loaded and not found, '; '.join(found[:4]) or 'page non chargée')
    finally:
        chrome.terminate()
    passed = sum(ok for _, ok in t.RESULTS)
    print(f'TOTAL {passed}/{len(t.RESULTS)}')
    return 0 if passed == len(t.RESULTS) else 1


if __name__ == '__main__':
    sys.exit(main())
