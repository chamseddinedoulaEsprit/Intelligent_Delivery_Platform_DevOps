"""Separate authenticated presentation service; original sealed API remains unchanged."""
import argparse
import json
import os
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit
from platform_lab.api import Runtime as BaseRuntime,Handler as BaseHandler,Server
from platform_lab.contracts import ContractError,validate_input
from platform_lab.store import clean,utc
from platform_lab.tools import example,execute
from platform_lab.models import Registry
from platform_lab.store import Store
from delivery_agents.catalog import SPECS
from .profiles import profile as old_profile
from .runtime import propose as old_propose,save,ROOT
from .review_v21 import profile,propose
from .workflow_v2 import prepare,run
from .semantic import context,review

class Runtime(BaseRuntime):
    def __init__(self,directory,campaign=None):
        self.campaign=Path(campaign).resolve() if campaign else None
        super().__init__(directory)
    def catalog(self):
        inputs={};provenance={}
        if self.campaign and (self.campaign/'inputs.json').exists():
            inputs=json.loads((self.campaign/'inputs.json').read_text())
            provenance=json.loads((self.campaign/'provenance.json').read_text())
        rows=[]
        for aid in SPECS:
            fixture=example(aid)
            if inputs.get(aid,{}).get('model_version'):
                fixture.update(model_version=inputs[aid]['model_version'],decision_at=utc())
            rows.append({**profile(aid),'legacy_profile':old_profile(aid),'example':inputs.get(aid,example(aid)), 'fixture_example':fixture,
                         'provenance':provenance.get(aid,{'kind':'fictional_presentation_fixture'})})
        return rows
    def submit(self,owner,payload):
        if self.shutting_down:raise RuntimeError('Service stopping')
        if not isinstance(payload,dict) or set(payload)-{'id','data','suite','mode'}:raise ContractError('Unknown fields')
        if payload.get('mode','personalized') not in ('personalized','comparison','legacy'):raise ContractError('Use personalized, comparison or legacy mode')
        if type(payload.get('suite',False)) is not bool:raise ContractError('suite must be boolean')
        if not payload.get('suite'):
            if payload.get('id') not in SPECS:raise ContractError('Unknown idea')
            validate_input(payload['id'],payload.get('data'))
        if clean(payload)!=payload:raise ContractError('Remove sensitive literals before submission')
        with self.lock:
            if self.queue.full():raise RuntimeError('Queue full')
            key=uuid.uuid4().hex;self.store.create_job(key,owner,payload)
            self.queue.put_nowait(key);self.metrics['jobs_submitted']+=1
        return key
    def work(self):
        while True:
            key=self.queue.get()
            if key is None:self.queue.task_done();return
            started=time.monotonic();results=[]
            try:
                payload=self.store.job(key)['input'];dest=self.directory/'campaigns'/key
                self.store.update_job(key,state='running',progress='Starting personalized workflow')
                cancel=lambda:self.store.job(key)['cancel_requested']
                def progress(stage,message,partial=None):
                    nonlocal results
                    if partial is not None:results=list(partial)
                    self.store.update_job(key,progress=stage+' · '+message,
                        result={'completed':len(results),'total':31 if payload.get('suite') else (2 if payload.get('mode')=='comparison' else 1),'results':results})
                if payload.get('suite'):
                    # All Docker mutations are fixed scoped lab operations, never model commands.
                    if cancel():answer={'results':[],'completed':0,'total':31,'cancelled':True}
                    else:
                        prepare(dest,progress)
                        answer=run(dest,progress,cancel)
                        if not answer['cancelled']:self.campaign=dest
                else:
                    dest.mkdir(parents=True);aid=payload['id'];p=payload['data']
                    progress('model',profile(aid)['name'])
                    # Owned offline versions can score edited fixture features; never uploaded models.
                    registry=self.registry;store=self.store;source={'kind':'unverified_user_input','scope':'User edited local input'}
                    if p.get('_fixture') is True:
                        source={'kind':'fictional_presentation_fixture','scope':'Editable synthetic demonstration input; not observed history'}
                    if self.campaign and (self.campaign/'inputs.json').exists():
                        expected=json.loads((self.campaign/'inputs.json').read_text()).get(aid)
                        if p.get('model_version') and p.get('model_version')==(expected or {}).get('model_version'):
                            registry=Registry(self.campaign/'models',Store(self.campaign/'workflow.sqlite'))
                        if p==expected:
                            store=Store(self.campaign/'workflow.sqlite');registry=Registry(self.campaign/'models',store)
                            source=json.loads((self.campaign/'provenance.json').read_text())[aid]
                    computed=execute(aid,p,store=store,registry=registry,audit_path=dest/'audit.jsonl')
                    if payload.get('mode')=='comparison':
                        results=[old_propose(aid,p,computed,source,budget=320)]
                        results[0]['profile_version']='profiles-v1'
                        if results[0].get('proposal'):
                            results[0]['verification']=review(aid,p,computed,results[0]['proposal'],context(aid,p,computed),results[0]['evidence_id'],False)
                        progress('completed_idea',aid+' · ancien profil',results)
                        if not cancel():results.append(propose(aid,p,computed,source,budget=320))
                    elif payload.get('mode')=='legacy':
                        legacy=old_propose(aid,p,computed,source,budget=320);legacy['profile_version']='profiles-v1'
                        if legacy.get('proposal'):
                            legacy['verification']=review(aid,p,computed,legacy['proposal'],context(aid,p,computed),legacy['evidence_id'],False)
                        results=[legacy]
                    else:results=[propose(aid,p,computed,source)]
                    answer={'results':results,'completed':len(results),'total':len(results),'authorizes_execution':False}
                    save(dest/'report.json',answer)
                results=answer['results'];answer['duration_seconds']=round(time.monotonic()-started,3)
                self.store.update_job(key,state='cancelled' if cancel() else 'completed',progress='Finished',result=answer)
            except Exception as exc:
                self.store.update_job(key,state='failed',progress='Failure retained',result={'results':results,'error':str(exc)})
            finally:
                with self.lock:self.metrics['jobs_finished']+=1
                self.queue.task_done()

class Handler(BaseHandler):
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/':
            raw=(ROOT/'model_workflow/dashboard.html').read_bytes()
            self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(raw)))
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers();return self.wfile.write(raw)
        if path in ('/api/agents','/api/workflow/latest','/api/comparison/latest'):
            if not self.auth():return
            runtime=self.server.runtime
            if path=='/api/agents':return self.sendj(runtime.catalog())
            if path=='/api/comparison/latest':
                files=sorted((ROOT/'lab/results/review-v2-20261005/final01/paired').glob('*.json'))
                return self.sendj({'results':[json.loads(f.read_text()) for f in files], 'completed':len(files),'total':72,
                    'scope':'Frozen paired evaluation; not new inference'})
            if not runtime.campaign or not (runtime.campaign/'report.json').exists():return self.sendj({'error':'No completed workflow report'},404)
            return self.sendj(json.loads((runtime.campaign/'report.json').read_text()))
        return super().do_GET()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8005)
    parser.add_argument('--data',default='lab/results/personalized-service')
    parser.add_argument('--campaign',default=None);args=parser.parse_args()
    old_auth=ROOT/'lab/results/hardened-service/auth.json'
    if old_auth.exists():os.environ.setdefault('IDP_HARD_AUTH_FILE',str(old_auth))
    runtime=Runtime(args.data,args.campaign);server=Server(('127.0.0.1',args.port),runtime);server.RequestHandlerClass=Handler
    print(json.dumps({'event':'startup','url':f'http://localhost:{args.port}','token_file':os.environ.get('IDP_HARD_AUTH_FILE',str(runtime.directory/'auth.json')),'tokens_printed':False}),flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        runtime.shutting_down=True;server.server_close();runtime.queue.put(None);runtime.worker.join(150);runtime.instance_lock.close()

if __name__=='__main__':main()
