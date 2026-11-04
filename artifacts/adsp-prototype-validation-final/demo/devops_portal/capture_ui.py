"""Capture rendered Django test fixtures in an existing browser; no real DB/session.

Run delivery.test_ui with IDP_UI_CAPTURE_DIR=<BASE_DIR>/ui-evidence first.
All pages are served by a GET-only loopback snapshot server, including static assets.
"""
import base64
import json
import re
import subprocess
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import websocket

BASE=Path(__file__).resolve().parent
OUT=BASE/'ui-evidence'
ASSETS=BASE/'delivery/static/idp'


def main():
    pages={name:(OUT/(name+'.html')).read_text(encoding='utf-8') for name in
           ('pipeline-failed','pipeline-running','pipeline-succeeded','agent','dashboard')}
    snapshots={}
    for name,html in pages.items():
        match=re.search(r'data-status-url="([^"]+)"',html)
        if match:
            snapshots[match[1]]=(OUT/(name+'.json')).read_bytes()
    requests=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            requests.append(('GET',self.path))
            key=self.path.strip('/').removesuffix('.html')
            if key in pages:
                # Explicit fixture label is part of every screenshot.
                html=pages[key].replace('<main id="main-content">',
                    '<main id="main-content"><p class="warning">Scénario synthétique · vérification visuelle de l’interface</p>')
                data=html.encode();mime='text/html; charset=utf-8'
            elif self.path in snapshots: data=snapshots[self.path];mime='application/json'
            elif self.path in ('/static/idp/ui.css','/static/idp/ui.js'):
                data=(ASSETS/self.path.rsplit('/',1)[-1]).read_bytes()
                mime='text/css' if self.path.endswith('.css') else 'text/javascript'
            else: self.send_error(404);return
            self.send_response(200);self.send_header('Content-Type',mime);self.end_headers();self.wfile.write(data)
        def do_POST(self):
            requests.append(('POST',self.path));self.send_error(405)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser_path=next((p for p in (Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'),
        Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')) if p.exists()),None)
    if not browser_path: raise RuntimeError('No installed browser; no installation attempted')
    profile=tempfile.TemporaryDirectory(prefix='idp-ui-browser-')
    browser=None;ws=None
    try:
        browser=subprocess.Popen([str(browser_path),'--headless=new','--disable-gpu','--no-first-run',
            '--no-default-browser-check','--remote-debugging-port=0','--remote-debugging-address=127.0.0.1',
            '--user-data-dir='+profile.name,'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW)
        active=Path(profile.name)/'DevToolsActivePort'
        for _ in range(100):
            if active.exists(): break
            time.sleep(.1)
        port=int(active.read_text().splitlines()[0])
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(urllib.request.Request(f'http://127.0.0.1:{port}/json/new?about:blank',method='PUT'),timeout=5) as response:
            target=json.load(response)
        ws=websocket.create_connection(target['webSocketDebuggerUrl'],timeout=20,suppress_origin=True)
        serial=0;errors=[]
        def call(method,params=None):
            nonlocal serial
            serial+=1;ws.send(json.dumps({'id':serial,'method':method,'params':params or {}}))
            while True:
                reply=json.loads(ws.recv())
                if reply.get('method')=='Runtime.exceptionThrown': errors.append(reply['params'])
                if reply.get('id')==serial:
                    if 'error' in reply:raise RuntimeError(reply['error']['message'])
                    return reply.get('result',{})
        def js(expression):return call('Runtime.evaluate',{'expression':expression,'returnByValue':True})['result'].get('value')
        call('Runtime.enable');call('Page.enable')
        checks=[]
        for name in pages:
            for width in (1360,360):
                call('Emulation.setDeviceMetricsOverride',{'width':width,'height':1000,'deviceScaleFactor':1,'mobile':width==360})
                call('Page.navigate',{'url':f'http://127.0.0.1:{server.server_port}/{name}.html'})
                time.sleep(1)
                details=js("({overflow:document.documentElement.scrollWidth>innerWidth, theme:!!document.querySelector('[data-theme-toggle]'), live:!!document.querySelector('[aria-live]'), copy:document.querySelectorAll('.copy-button').length})")
                checks.append({'page':name,'width':width,**details})
                if width==1360:
                    screenshot=call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})
                    (OUT/(name+'.png')).write_bytes(base64.b64decode(screenshot['data']))
                if name=='pipeline-running' and width==360:
                    js("document.querySelector('[data-drawer]').click()")
                    assert js("document.querySelector('dialog').open"),'drawer did not open'
                    js("document.querySelector('[data-close-drawer]').click()")
                    call('Emulation.setEmulatedMedia',{'features':[{'name':'prefers-reduced-motion','value':'reduce'}]})
                    assert js("getComputedStyle(document.querySelector('.state-icon')).animationName")=='none'
                    call('Emulation.setEmulatedMedia',{'features':[]})
                if name=='dashboard':
                    js("document.querySelector('[data-filter=FAILED]').click()")
                    assert js("[...document.querySelectorAll('[data-pipeline-card]:not([hidden])')].every(x=>['FAILED','COMPLETED_WITH_ERRORS','TIMED_OUT'].includes(x.dataset.status))")
                js("document.querySelector('[data-theme-toggle]').click()")
                assert js("['light','dark'].includes(document.documentElement.dataset.theme)")
        assert not errors, 'JavaScript runtime errors'
        assert not any(x['overflow'] for x in checks), 'Horizontal page overflow'
        assert not any(method=='POST' for method,_ in requests), 'Automatic POST observed'
        report={'scope':'Synthetic Django test fixtures, browser rendering only','checks':checks,
            'javascript_errors':len(errors),'automatic_posts':sum(m=='POST' for m,_ in requests),
            'drawer':'passed','filters':'passed','reduced_motion':'passed','theme':'passed'}
        (OUT/'browser-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(report,ensure_ascii=False))
    finally:
        if ws: ws.close()
        if browser:
            browser.terminate()
            try: browser.wait(timeout=10)
            except subprocess.TimeoutExpired: browser.kill();browser.wait(timeout=5)
        server.shutdown();server.server_close()
        # Temporary browser profile only, never a user's browser or project database.
        try: profile.cleanup()
        except PermissionError: pass


if __name__=='__main__':main()
