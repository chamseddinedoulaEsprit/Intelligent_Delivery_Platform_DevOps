from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import json
import argparse
import threading
import uuid
from datetime import datetime, timezone
from delivery_agents.catalog import catalog as agent_catalog, SPECS
from delivery_agents.examples import example as agent_example
from delivery_agents.runtime import run as agent_run
from model_lab import catalog,predict
from examples import example
ROOT=Path(__file__).resolve().parent
JOBS={}
JOB_LOCK=threading.Lock()

def submit(body):
 mode=body.get('mode','tools')
 if mode not in ('tools','llm'):raise ValueError('Unknown mode')
 ids=list(SPECS) if body.get('suite') is True else [body['id']]
 if any(i not in SPECS for i in ids):raise ValueError('Unknown idea')
 if body.get('suite') is not True and not isinstance(body.get('data'),dict):raise ValueError('JSON object required')
 with JOB_LOCK:
  if any(j['status']=='running' for j in JOBS.values()):raise ValueError('A test is already running')
  key=uuid.uuid4().hex
  job={'id':key,'status':'running','mode':mode,'total':len(ids),'completed':0,'current':None,'progress':'Démarrage','results':[],
       'started_at':datetime.now(timezone.utc).isoformat(),'scope':'fictional_fixture_suite' if len(ids)>1 else 'submitted_case'}
  JOBS[key]=job
 def worker():
  directory=ROOT/'lab/results/interface-agents31'/key
  try:
   directory.mkdir(parents=True,exist_ok=False)
   for aid in ids:
    job['current']=aid
    data=agent_example(aid) if body.get('suite') is True else body['data']
    try:result=agent_run(aid,data,mode,lambda message:job.update(progress=message),audit_path=directory/'audit.jsonl')
    except Exception as exc:result={'idea':aid,'error':str(exc),'authorizes_execution':False}
    job['results'].append(result);job['completed']+=1
    (directory/(aid+'.json')).write_text(json.dumps({'input':data,'result':result},ensure_ascii=False,indent=2),encoding='utf-8')
   job.update(status='completed',progress='Rapport disponible',current=None)
  except Exception as exc:job.update(status='failed',progress=str(exc))
  finally:
   job['finished_at']=datetime.now(timezone.utc).isoformat()
   (directory/'report.json').write_text(json.dumps(job,ensure_ascii=False,indent=2),encoding='utf-8')
 threading.Thread(target=worker,daemon=True).start()
 return {'job_id':key}
class Handler(BaseHTTPRequestHandler):
 def sendj(self,obj,status=200):
  raw=json.dumps(obj,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
 def do_GET(self):
  if self.path=='/api/agents':return self.sendj(agent_catalog())
  if self.path.startswith('/api/jobs/'):
   key=self.path.rsplit('/',1)[-1]
   with JOB_LOCK:job=JOBS.get(key)
   return self.sendj(job) if job else self.sendj({'error':'Unknown job'},404)
  if self.path=='/api/catalog':return self.sendj(catalog())
  if self.path=='/':
   raw=(ROOT/'index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();return self.wfile.write(raw)
  return self.sendj({'error':'not found'},404)
 def do_POST(self):
  try:
   size=int(self.headers.get('Content-Length','0'))
   if size<0 or size>2000000:return self.sendj({'error':'Payload too large'},413)
   b=json.loads(self.rfile.read(size) or b'{}')
   if self.path=='/api/agent-example':return self.sendj(agent_example(b['id']))
   if self.path=='/api/agent-run':return self.sendj(submit(b),202)
   if self.path=='/api/example':return self.sendj(example(b['id'],b.get('mode','real')))
   if self.path=='/api/predict':return self.sendj(predict(b['id'],b.get('data',{}),b.get('mode','real'),b.get('version')))
   return self.sendj({'error':'not found'},404)
  except Exception as e:return self.sendj({'error':str(e)},400)
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8000);args=parser.parse_args()
 print(f'Open http://127.0.0.1:{args.port} — 31 specialist agents',flush=True)
 ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
