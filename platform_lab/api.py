"""Loopback-only authenticated local API, bounded durable jobs and cancellation."""
import argparse
import hashlib
import hmac
import json
import os
import queue
import secrets
import threading
import time
import uuid
from collections import Counter,deque
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from . import VERSION
from .store import Store,clean,utc
from .models import Registry
from .tools import execute,example
from .contracts import validate_input,ContractError,input_schema
from delivery_agents.catalog import catalog,SPECS

from hybrid_analyzers.api_extension import HybridRuntimeMixin, HybridHandlerMixin, execute_hybrid_analysis

ROOT=Path(__file__).resolve().parents[1]

class Runtime(HybridRuntimeMixin):
    def __init__(self,directory,*,queue_size=16,body_limit=2_000_000,retention_days=30):
        self.directory=Path(directory);self.directory.mkdir(parents=True,exist_ok=True)
        import fcntl
        self.instance_lock=(self.directory/'runtime.lock').open('a')
        try:fcntl.flock(self.instance_lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            self.instance_lock.close();raise RuntimeError('Another service owns this data directory')
        self.store=Store(self.directory/'platform.sqlite');self.registry=Registry(self.directory/'models',self.store)
        self.queue=queue.Queue(maxsize=queue_size);self.body_limit=body_limit;self.retention_days=retention_days
        self.metrics=Counter();self.lock=threading.Lock();self.requests={};self.shutting_down=False
        self.recovered=self.store.recover();self.store.retain(retention_days)
        auth_path=Path(os.environ.get('IDP_HARD_AUTH_FILE',str(self.directory/'auth.json')))
        if not auth_path.exists():
            auth_path.write_text(json.dumps({'accounts':[{'name':'local-operator','role':'operator','token':secrets.token_urlsafe(32)},
                {'name':'local-viewer','role':'viewer','token':secrets.token_urlsafe(32)}]},indent=2),encoding='utf-8')
            os.chmod(auth_path,0o600)
        self.auth=json.loads(auth_path.read_text())['accounts']
        if not self.auth or any(a.get('role') not in ('viewer','operator','admin') or len(a.get('token',''))<32 for a in self.auth):raise ValueError('Invalid auth configuration')
        self.worker=threading.Thread(target=self.work,daemon=True);self.worker.start()
    def account(self,token):
        for a in self.auth:
            if hmac.compare_digest(a['token'],token):return {'name':a['name'],'role':a['role']}
        return None
    def quota(self,owner):
        now=time.monotonic()
        with self.lock:
            times=self.requests.setdefault(owner,deque())
            while times and times[0]<now-60:times.popleft()
            if len(times)>=60:return False
            times.append(now)
        return True
    def submit(self,owner,payload):
        if self.shutting_down:raise RuntimeError('Service stopping')
        if not isinstance(payload,dict) or set(payload)-{'id','data','mode','suite'}:raise ContractError('Unknown submission fields')
        mode=payload.get('mode','tools')
        if mode not in ('tools','llm'):raise ContractError('Invalid mode')
        if 'suite' in payload and type(payload['suite']) is not bool:raise ContractError('suite must be boolean')
        ids=list(SPECS) if payload.get('suite') else [payload.get('id')]
        if any(aid not in SPECS for aid in ids):raise ContractError('Unknown idea')
        if not payload.get('suite'):validate_input(ids[0],payload.get('data'))
        if clean(payload)!=payload:
            raise ContractError('Sensitive literals must be removed or replaced by secret references before submission; redaction must not change calculation inputs')
        with self.lock:
            if self.queue.full():raise RuntimeError('Queue full')
            key=uuid.uuid4().hex;self.store.create_job(key,owner,payload)
            self.queue.put_nowait(key);self.metrics['jobs_submitted']+=1
        return key
    def work(self):
        while True:
            key=self.queue.get()
            if key is None:self.queue.task_done();return
            start=time.monotonic();results=[]
            try:
                job=self.store.job(key);payload=job['input'];self.store.update_job(key,state='running',progress='Starting')
                if '_hybrid_analysis' in payload:
                    execute_hybrid_analysis(self,key,payload,lambda:self.store.job(key)['cancel_requested'])
                    continue
                ids=list(SPECS) if payload.get('suite') else [payload['id']]
                for aid in ids:
                    if self.store.job(key)['cancel_requested']:break
                    self.store.update_job(key,progress='Computing '+aid)
                    p=example(aid) if payload.get('suite') else payload['data']
                    calculation_start=time.monotonic()
                    try:
                        result=execute(aid,p,store=self.store,registry=self.registry,audit_path=self.directory/'audit.jsonl')
                        result.update(idea=aid,fixture=p.get('_fixture') is True,llm={'status':'not_requested'})
                        if payload.get('mode')=='llm':
                            from .explanation import explain
                            self.store.update_job(key,progress='Explaining '+aid)
                            result['llm']=explain(aid,result,cancel=lambda:self.store.job(key)['cancel_requested'])
                    except Exception as exc:
                        result={'idea':aid,'status':'error','error':str(exc),'authorizes_execution':False}
                        with self.lock:self.metrics['calculation_errors']+=1
                    result['duration_seconds']=time.monotonic()-calculation_start
                    with self.lock:
                        self.metrics['calculations']+=1
                        self.metrics['calculation_seconds_total']+=result['duration_seconds']
                        if result.get('llm',{}).get('status') in ('blocked','invalid'):self.metrics['llm_errors']+=1
                    receipt=self.store.event(key+':'+aid,'agent_result',p,result,{'scope':'fictional_lab' if p.get('_fixture') else 'unverified_input','idea':aid})
                    result['event_id']=receipt['id'];results.append(result)
                    self.store.update_job(key,result={'results':results,'total':len(ids),'completed':len(results)})
                cancelled=self.store.job(key)['cancel_requested']
                self.store.update_job(key,state='cancelled' if cancelled else 'completed',progress='Finished',
                    result={'results':results,'total':len(ids),'completed':len(results),'duration_seconds':time.monotonic()-start})
            except Exception as exc:self.store.update_job(key,state='failed',progress=str(exc),result={'results':results,'error':str(exc)})
            finally:
                with self.lock:self.metrics['jobs_finished']+=1;self.metrics['job_duration_seconds_total']+=time.monotonic()-start
                self.queue.task_done()
    def readiness(self):
        storage=self.store.integrity();ollama={'status':'unavailable'}
        try:
            from lab.llm import OllamaClient
            tags=OllamaClient().request('/api/tags',timeout=2)
            names=[m['name'] for m in tags.get('models',[])];ollama={'status':'available' if 'llama3.1:8b' in names else 'model_missing','models':names}
        except Exception as exc:ollama['error']=str(exc)
        return {'api':'ready' if self.worker.is_alive() and not self.shutting_down else 'not_ready','storage':storage,
                'ollama':ollama,'specialized_tools_available':storage['sqlite']=='ok','llm_available':ollama['status']=='available'}

class Handler(HybridHandlerMixin,BaseHTTPRequestHandler):
    server_version='IDP-HardenedLab/1'
    def setup(self):super().setup();self.connection.settimeout(8)
    def log_message(self,fmt,*args):
        # No auth headers, request JSON or user-supplied paths in operational logs.
        print(json.dumps({'at':utc(),'component':'api','event':'http_response'}),flush=True)
    def sendj(self,value,status=200):
        with self.server.runtime.lock:self.server.runtime.metrics['http_status_'+str(status)]+=1
        raw=json.dumps(clean(value),ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
    def auth(self,write=False):
        header=self.headers.get('Authorization','')
        account=self.server.runtime.account(header[7:] if header.startswith('Bearer ') else '')
        if not account:self.sendj({'error':'Authentication required'},401);return None
        if write and account['role'] not in ('operator','admin'):self.sendj({'error':'Operator role required'},403);return None
        if not self.server.runtime.quota(account['name']):self.sendj({'error':'Local quota exceeded'},429);return None
        return account
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/health/live':return self.sendj({'status':'alive','version':VERSION})
        if path=='/':
            raw=(ROOT/'platform_lab/dashboard.html').read_bytes()
            self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(raw)))
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers();return self.wfile.write(raw)
        account=self.auth()
        if not account:return
        runtime=self.server.runtime
        try:
            if path=='/health/ready':return self.sendj(runtime.readiness())
            if path=='/api/agents':
                rows=catalog()
                for row in rows:row['example']=example(row['id']);row['maturity']='hardened_lab_prototype';row['inference_training']=False
                return self.sendj(rows)
            if path.startswith('/api/schemas/'):
                return self.sendj(input_schema(path.rsplit('/',1)[-1]))
            if path=='/api/metrics':
                import resource
                usage=resource.getrusage(resource.RUSAGE_SELF)
                return self.sendj({'counters':dict(runtime.metrics),'queue_depth':runtime.queue.qsize(),'storage':runtime.store.counts(),
                    'resources':{'max_rss_kib_linux':usage.ru_maxrss,'user_cpu_seconds':usage.ru_utime,'system_cpu_seconds':usage.ru_stime},'scope':'single_local_worker'})
            if path.startswith('/api/jobs/'):
                job=runtime.store.job(path.rsplit('/',1)[-1])
                if not job:return self.sendj({'error':'Not found'},404)
                if job['owner']!=account['name'] and account['role']!='admin':return self.sendj({'error':'Not permitted'},403)
                job.pop('input',None);return self.sendj(job)
            return self.sendj({'error':'Not found'},404)
        except Exception as exc:return self.sendj({'error':str(exc)},400)
    def do_POST(self):
        account=self.auth(write=True)
        if not account:return
        runtime=self.server.runtime
        try:
            origin=self.headers.get('Origin')
            if origin and origin not in (f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'):
                return self.sendj({'error':'Cross-origin request denied'},403)
            if self.headers.get_content_type()!='application/json':return self.sendj({'error':'JSON content type required'},415)
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=runtime.body_limit:return self.sendj({'error':'Payload limit'},413)
            if self.headers.get('Transfer-Encoding'):return self.sendj({'error':'Transfer encoding unsupported'},400)
            body=json.loads(self.rfile.read(size),parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Nonfinite JSON')))
            path=urlsplit(self.path).path
            if path=='/api/agent-run':return self.sendj({'job_id':runtime.submit(account['name'],body)},202)
            if path.startswith('/api/jobs/') and path.endswith('/cancel'):
                key=path.split('/')[3];job=runtime.store.job(key)
                if not job:return self.sendj({'error':'Not found'},404)
                if job['owner']!=account['name'] and account['role']!='admin':return self.sendj({'error':'Not permitted'},403)
                runtime.store.update_job(key,cancel=True);return self.sendj({'cancel_requested':True,'semantics':'Cooperative at operation boundaries; in-flight local model call has a finite deadline'})
            return self.sendj({'error':'Not found'},404)
        except RuntimeError as exc:return self.sendj({'error':str(exc)},429)
        except Exception as exc:return self.sendj({'error':str(exc)},400)

class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,runtime):
        if address[0] not in ('127.0.0.1','::1'):raise ValueError('Only loopback binding is authorized for this laboratory')
        self.runtime=runtime;self.slots=threading.BoundedSemaphore(8);super().__init__(address,Handler)
    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            try:request.sendall(b'HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
            finally:self.close_request(request)
            return
        try:super().process_request(request,address)
        except Exception:self.slots.release();raise
    def process_request_thread(self,request,address):
        try:super().process_request_thread(request,address)
        finally:self.slots.release()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=int(os.environ.get('IDP_HARD_PORT','8003')))
    parser.add_argument('--data',default=os.environ.get('IDP_HARD_DATA',str(ROOT/'lab/results/hardened-service')))
    args=parser.parse_args();runtime=Runtime(args.data,retention_days=int(os.environ.get('IDP_HARD_RETENTION_DAYS','30')),
        queue_size=int(os.environ.get('IDP_HARD_QUEUE_SIZE','16')),body_limit=int(os.environ.get('IDP_HARD_BODY_LIMIT','2000000')))
    server=Server(('127.0.0.1',args.port),runtime)
    (runtime.directory/'runtime.pid').write_text(str(os.getpid()),encoding='ascii')
    print(json.dumps({'at':utc(),'event':'startup','version':VERSION,'url':f'http://localhost:{args.port}',
        'auth_file':str(runtime.directory/'auth.json'),'tokens_printed':False,'recovered_jobs':runtime.recovered}),flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        runtime.shutting_down=True;server.server_close();runtime.queue.put(None)
        runtime.worker.join(150);runtime.instance_lock.close()

if __name__=='__main__':main()
