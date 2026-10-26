"""Real headless-browser screenshots of the running demo (localhost:8010) for the evaluation slides.
Writes to screenshots/evaluation/ only; existing captures are not touched."""
import base64,json,subprocess,time,urllib.request,uuid,shutil
from pathlib import Path
import websocket
from launch import OUT,PORTAL,PYTHON,environment

HTTPX='37d8091e-dd87-4ab8-a2d8-86cf9196c6f1'

def main():
    chrome=Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')
    if not chrome.exists():chrome=Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
    assert chrome.exists(),'No existing browser; nothing installed'
    target_dir=OUT/'screenshots'/'evaluation';target_dir.mkdir(parents=True,exist_ok=True)
    profile=OUT/'demo'/('browser-profile-'+uuid.uuid4().hex);profile.mkdir()
    browser=subprocess.Popen([str(chrome),'--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check',
        '--remote-debugging-port=0','--remote-debugging-address=127.0.0.1','--user-data-dir='+str(profile),'about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    ws=None
    try:
        active=profile/'DevToolsActivePort'
        for _ in range(100):
            if active.exists():break
            time.sleep(.1)
        port=int(active.read_text().splitlines()[0])
        op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with op.open(urllib.request.Request(f'http://127.0.0.1:{port}/json/new?about:blank',method='PUT'),timeout=5) as r:t=json.load(r)
        ws=websocket.create_connection(t['webSocketDebuggerUrl'],timeout=30,suppress_origin=True)
        serial=0
        def call(method,params=None):
            nonlocal serial
            serial+=1;ws.send(json.dumps({'id':serial,'method':method,'params':params or {}}))
            while True:
                reply=json.loads(ws.recv())
                if reply.get('id')==serial:
                    if 'error' in reply:raise RuntimeError(reply['error']['message'])
                    return reply.get('result',{})
        code=("import django;django.setup()\nfrom django.test import Client\nfrom django.contrib.auth import get_user_model\n"
              "from django.conf import settings\nimport json\nc=Client();c.force_login(get_user_model().objects.get(username='isolated-ci-owner'))\n"
              "print(json.dumps({'name':settings.SESSION_COOKIE_NAME,'value':c.cookies[settings.SESSION_COOKIE_NAME].value}))\n")
        session=json.loads(subprocess.check_output([str(PYTHON),'-B','-c',code],cwd=PORTAL,env=environment(),text=True))
        call('Network.enable');call('Page.enable')
        call('Network.setCookie',{**session,'url':'http://127.0.0.1:8010','httpOnly':True,'sameSite':'Strict'})
        call('Emulation.setDeviceMetricsOverride',{'width':1440,'height':1100,'deviceScaleFactor':1,'mobile':False})
        rows=json.loads((OUT/'evidence/full-evaluation.json').read_text(encoding='utf-8'))['rows']
        pages=[('00-agent-dashboard','/validation/'),('01-models','/validation/models/'),('02-memory','/validation/memory/'),
               ('03-architecture','/validation/architecture/'),('10-real-httpx-pipeline','/workspace/pipelines/'+HTTPX+'/')]
        pages+=[('20-trace-'+r['idea'].replace('.','-'),'/validation/trace/'+r['run_id']+'/') for r in rows if r['scenario']=='primary']
        records=[]
        for name,path in pages:
            call('Page.navigate',{'url':'http://127.0.0.1:8010'+path})
            for _ in range(80):
                if call('Runtime.evaluate',{'expression':'document.readyState','returnByValue':True}).get('result',{}).get('value')=='complete':break
                time.sleep(.1)
            time.sleep(.3)
            body=call('Runtime.evaluate',{'expression':'document.body.innerText','returnByValue':True})['result']['value']
            if 'Server Error (500)' in body or 'Not Found' in body:raise RuntimeError('page_failed:'+name)
            height=min(12000,int(call('Page.getLayoutMetrics')['cssContentSize']['height']))
            data=call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':True,'clip':{'x':0,'y':0,'width':1440,'height':height,'scale':1}})['data']
            (target_dir/f'{name}.png').write_bytes(base64.b64decode(data))
            records.append({'name':name,'path':path,'file':f'screenshots/evaluation/{name}.png','height':height,
                            'source':'real headless browser rendering of running Django localhost:8010'})
            print(name,height,flush=True)
        (target_dir/'captures.json').write_text(json.dumps(records,indent=2))
        call('Network.clearBrowserCookies');call('Browser.close')
    finally:
        if ws:ws.close()
        if browser.poll() is None:browser.terminate()
        shutil.rmtree(profile,ignore_errors=True)
if __name__=='__main__':main()
