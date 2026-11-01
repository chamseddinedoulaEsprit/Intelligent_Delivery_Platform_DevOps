"""Interactive layer checked in a real headless Chrome: health panel, command palette, keyboard shortcuts,
dependency graph, reasoning stepper, live indicator, theme switch. No click changes server data.

Optional: python -B ui_interactive_test.py <screenshot folder>  (PNG captures, light and dark)."""
import base64
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import live_browser_test as t

SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ERRORS = """window.__uiErrors = [];
addEventListener('error', e => window.__uiErrors.push(String(e.message)));
addEventListener('unhandledrejection', e => window.__uiErrors.push(String(e.reason)));"""


def key(p, k, code, vk, modifiers=0):
    for kind in ('keyDown', 'keyUp'):
        p.send('Input.dispatchKeyEvent', type=kind, key=k, code=code, windowsVirtualKeyCode=vk, modifiers=modifiers,
               **({'text': k} if kind == 'keyDown' and len(k) == 1 and not modifiers else {}))


def shot(p, name):
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        (SHOTS / f'{name}.png').write_bytes(base64.b64decode(p.send('Page.captureScreenshot', format='png')['data']))


def errors(p):
    return p.js('window.__uiErrors || []') or []


def main():
    session_file = t.HERE / 'live_session.txt'
    t.helper('session', str(session_file))
    run_id, inv_id = t.helper('latest').split()
    profile = tempfile.mkdtemp(prefix='idp-chrome-')
    chrome = subprocess.Popen([t.CHROME, '--headless=new', '--remote-debugging-port=9336', '--remote-allow-origins=*',
                               f'--user-data-dir={profile}', '--no-first-run', '--window-size=1366,900', 'about:blank'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                target = next(x for x in json.load(urllib.request.urlopen('http://127.0.0.1:9336/json/list')) if x['type'] == 'page'); break
            except Exception:
                time.sleep(0.2)
        p = t.Page(target['webSocketDebuggerUrl'])
        p.send('Page.enable')
        p.send('Page.addScriptToEvaluateOnNewDocument', source=ERRORS)
        p.send('Emulation.setDeviceMetricsOverride', width=1366, height=900, deviceScaleFactor=1, mobile=False)
        p.send('Network.setCookie', name='adsp_demo_session', value=session_file.read_text().strip(), url=t.BASE, httpOnly=True)
        session_file.unlink()

        # 1. Dashboard: health panel built from the cards, legend filters them.
        p.goto(t.BASE + '/workspace/')
        t.check('panneau santé affiché', p.wait("!!document.querySelector('[data-js=health] .donut')"))
        cards, dots = p.js("[document.querySelectorAll('[data-pipeline-card]').length, document.querySelectorAll('[data-js=health] .pulse a').length]")
        t.check('une pastille par pipeline', cards > 0 and cards == dots, f'{cards} cartes, {dots} pastilles')
        t.check('taux de réussite lisible', p.js("/^(\\d+ %|—)$/.test(document.querySelector('[data-h=rate]').textContent)"))
        t.check('dates relatives ajoutées', p.js("!!document.querySelector('[data-js=ago]')"))
        p.js("document.querySelector('[data-health-filter=FAILED]').click(); true")
        t.check('légende du graphique = filtre', p.wait("document.querySelector('[data-filter=FAILED]').getAttribute('aria-pressed') === 'true' && [...document.querySelectorAll('[data-pipeline-card]:not([hidden])')].every(c => ['FAILED','TIMED_OUT','COMPLETED_WITH_ERRORS'].includes(c.dataset.status))"))
        p.js("document.querySelector('[data-filter=all]').click(); true")
        t.check('lien actif signalé dans le menu', p.js("document.querySelector('.workspace-nav a[aria-current=page]')?.getAttribute('href') === '/workspace/'"))
        t.check('indicateur « En direct » connecté', p.wait("document.querySelector('[data-js=live-pill]')?.dataset.state === 'on'", 8))
        time.sleep(0.8)
        shot(p, '1-dashboard-clair')

        # 2. Command palette: Ctrl+K, type, Enter = same-document navigation.
        p.js("window.__marker = 'same'; true")
        key(p, 'k', 'KeyK', 75, modifiers=2)
        t.check('Ctrl+K ouvre la palette', p.wait("!!document.querySelector('.palette input') && document.activeElement === document.querySelector('.palette input')", 4))
        p.send('Input.insertText', text='projet')
        t.check('recherche filtrée et surlignée', p.wait("document.querySelector('.palette [aria-selected=true]')?.textContent.toLowerCase().includes('projet') && !!document.querySelector('.palette mark')", 4))
        shot(p, '2-palette')
        key(p, 'Enter', 'Enter', 13)
        t.check('Entrée ouvre la page sans rechargement', p.wait("location.pathname === '/projects/' && window.__marker === 'same' && !document.querySelector('.palette')"))
        key(p, 'Escape', 'Escape', 27)

        # 3. Keyboard: g then d, and t for the theme.
        p.js("document.activeElement?.blur(); true")
        key(p, 'g', 'KeyG', 71); key(p, 'd', 'KeyD', 68)
        t.check('raccourci g puis d', p.wait("location.pathname === '/workspace/' && window.__marker === 'same'"))
        before = p.js("document.documentElement.dataset.theme || ''")
        key(p, 't', 'KeyT', 84)
        t.check('raccourci t change le thème', p.wait(f"(document.documentElement.dataset.theme || '') !== {json.dumps(before)}", 4))
        time.sleep(1)
        shot(p, '3-dashboard-sombre')

        # 4. Pipeline: progress and dependency graph.
        p.goto(t.BASE + f'/workspace/pipelines/{run_id}/')
        t.check('progression des étapes', p.wait("/\\d+\\/\\d+ étapes terminées/.test(document.querySelector('[data-js=progress]')?.textContent || '')"))
        edges, declared = p.js("[document.querySelectorAll('svg.dag > g > path').length, [...document.querySelectorAll('ol.timeline > li[data-job]')].reduce((n, li) => n + li.dataset.parents.split('|').filter(Boolean).length, 0)]")
        t.check('graphe : une flèche par dépendance déclarée', edges == declared, f'{edges} flèches, {declared} dépendances')
        time.sleep(0.6)
        shot(p, '4-pipeline-sombre')

        # 5. Agent: stepper read from the recorded trace.
        p.goto(t.BASE + f'/investigations/{inv_id}/agent/')
        steps, kinds = p.js("[document.querySelectorAll('[data-js=stepper] li.done').length, new Set([...document.querySelectorAll('#agent-trace li[data-kind]')].map(l => l.dataset.kind === 'explanation' ? 'explain' : l.dataset.kind).filter(k => ['plan','delegate','observe','explain','evaluate','judge','decide','final'].includes(k)).concat(JSON.parse(document.querySelector('#live-snapshot').textContent).has_agent_answer ? ['final'] : [])).size]")
        t.check('étapes du raisonnement = trace enregistrée', p.js("!!document.querySelector('[data-js=stepper]')") and steps == kinds, f'{steps} allumées, {kinds} types')
        key(p, 't', 'KeyT', 84)
        time.sleep(1)
        shot(p, '5-agent-clair')

        # 6. Live indicator journal and no script error anywhere.
        p.js("document.querySelector('[data-js=live-pill]').click(); true")
        t.check('journal d’activité ouvert', p.wait("!!document.querySelector('.activity li')", 4))
        key(p, 'Escape', 'Escape', 27)
        t.check('aucune erreur JavaScript', not errors(p), '; '.join(errors(p))[:300])

        # 7. Phone width: no horizontal scroll.
        p.send('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=2, mobile=True)
        p.goto(t.BASE + '/workspace/')
        time.sleep(0.8)
        t.check('mobile : pas de défilement horizontal', p.js("document.documentElement.scrollWidth <= innerWidth + 1"), p.js("document.documentElement.scrollWidth + ' > ' + innerWidth"))
        shot(p, '6-mobile')
    finally:
        chrome.terminate()
    passed = sum(ok for _, ok in t.RESULTS)
    print(f'TOTAL {passed}/{len(t.RESULTS)}')
    sys.exit(0 if passed == len(t.RESULTS) else 1)


if __name__ == '__main__':
    main()
