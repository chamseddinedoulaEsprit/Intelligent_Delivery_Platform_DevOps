"""Real Chromium screenshots of the running loopback demo, no fabricated UI."""
import base64,json,os,subprocess,sys,time,urllib.request,uuid
from pathlib import Path
import websocket
from launch import ROOT,OUT,PORTAL,PYTHON,environment

def main():
    chrome=Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')
    if not chrome.exists():chrome=Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
    assert chrome.exists(),'No existing browser; nothing installed'
    profile=OUT/'demo'/('browser-profile-'+uuid.uuid4().hex);profile.mkdir(exist_ok=True)
    browser=subprocess.Popen([str(chrome),'--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--remote-debugging-address=127.0.0.1','--user-data-dir='+str(profile),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    ws=None
    try:
        active=profile/'DevToolsActivePort'
        for _ in range(100):
            if active.exists():break
            if browser.poll() is not None:raise RuntimeError('browser_exited')
            time.sleep(.1)
        port=int(active.read_text().splitlines()[0])
        op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with op.open(urllib.request.Request(f'http://127.0.0.1:{port}/json/new?about:blank',method='PUT'),timeout=5) as r:target=json.load(r)
        ws=websocket.create_connection(target['webSocketDebuggerUrl'],timeout=20,suppress_origin=True)
        serial=0
        def call(method,params=None):
            nonlocal serial
            serial+=1;ws.send(json.dumps({'id':serial,'method':method,'params':params or {}}))
            while True:
                reply=json.loads(ws.recv())
                if reply.get('id')==serial:
                    if 'error' in reply:raise RuntimeError(reply['error']['message'])
                    return reply.get('result',{})
        # Only an isolated test-user session. Captured in process memory, never logged.
        code="""import django;django.setup()
from django.test import Client
from django.contrib.auth import get_user_model
from django.conf import settings
import json
c=Client();c.force_login(get_user_model().objects.get(username='isolated-ci-owner'))
print(json.dumps({'name':settings.SESSION_COOKIE_NAME,'value':c.cookies[settings.SESSION_COOKIE_NAME].value}))
"""
        session=json.loads(subprocess.check_output([str(PYTHON),'-B','-c',code],cwd=PORTAL,env=environment(),text=True))
        call('Network.enable');call('Page.enable')
        call('Network.setCookie',{**session,'url':'http://127.0.0.1:8010','httpOnly':True,'sameSite':'Strict'})
        call('Emulation.setDeviceMetricsOverride',{'width':1440,'height':1100,'deviceScaleFactor':1,'mobile':False})
        runs=json.loads((OUT/'evidence/fixture-runs.json').read_text(encoding='utf-8'))
        real=json.loads((ROOT/'artifacts/real-devops-integration-review/live-import-result.json').read_text())
        pages=[('agent-dashboard','/validation/'),('architecture','/validation/architecture/'),('real-github','/validation/real/'),('memory','/validation/memory/'),('shared-model-profiles','/validation/models/'),('idea-six-requirements','/validation/idea/1.01/'),('real-pipeline-evidence','/workspace/pipelines/'+real['supervisor_summary']['pipeline']+'/')]
        # Select only the current user's stored investigation IDs via Django.
        invcode="""import django;django.setup()
from supervisor.models import Investigation
print(Investigation.objects.filter(requested_by__username='isolated-ci-owner',goal='failed_pipeline').order_by('-created_at').first().pk)
"""
        inv=subprocess.check_output([str(PYTHON),'-B','-c',invcode],cwd=PORTAL,env=environment(),text=True).strip()
        pages.append(('real-supervisor','/investigations/'+inv+'/'))
        pages += [('trace-'+r['idea'].replace('.','-'),'/validation/trace/'+r['id']+'/') for r in runs if r['scenario']=='primary']
        records=[]
        for name,path in pages:
            call('Page.navigate',{'url':'http://127.0.0.1:8010'+path})
            for _ in range(60):
                ready=call('Runtime.evaluate',{'expression':'document.readyState','returnByValue':True})
                if ready.get('result',{}).get('value')=='complete':break
                time.sleep(.1)
            time.sleep(.25)
            body=call('Runtime.evaluate',{'expression':'document.body.innerText','returnByValue':True})['result']['value']
            if 'Server Error (500)' in body or 'Not Found' in body:raise RuntimeError('page_failed:'+name)
            metrics=call('Page.getLayoutMetrics');height=min(12000,int(metrics['cssContentSize']['height']))
            data=call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':True,'clip':{'x':0,'y':0,'width':1440,'height':height,'scale':1}})['data']
            target=OUT/'screenshots'/f'{name}.png';target.write_bytes(base64.b64decode(data))
            records.append({'name':name,'path':path,'file':'screenshots/'+target.name,'width':1440,'height':height,'visible_characters':len(body),'source':'real headless browser rendering of running Django localhost:8010'})
            print(name,height,flush=True)
        (OUT/'evidence/browser-captures.json').write_text(json.dumps(records,indent=2))
        call('Network.clearBrowserCookies')
        call('Browser.close')
    finally:
        if ws:ws.close()
        if browser.poll() is None:browser.terminate()
if __name__=='__main__':main()
