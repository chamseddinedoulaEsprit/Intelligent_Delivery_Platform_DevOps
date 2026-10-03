"""Real HTTP integration check; fixture suite and optional real local model call."""
import argparse
import json
import time
import urllib.request
from .test_agents import EXPECTED

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8002);parser.add_argument('--llm',action='store_true');args=parser.parse_args()
 base=f'http://127.0.0.1:{args.port}'
 def request(path,body=None):
  data=json.dumps(body).encode() if body else None
  req=urllib.request.Request(base+path,data=data,headers={'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=10) as r:return json.load(r)
 assert len(request('/api/agents'))==31
 if args.llm:
  body={'id':'2.03','data':request('/api/agent-example',{'id':'2.03'}),'mode':'llm'}
 else:body={'suite':True,'mode':'tools'}
 key=request('/api/agent-run',body)['job_id'];deadline=time.monotonic()+(300 if args.llm else 90)
 while time.monotonic()<deadline:
  job=request('/api/jobs/'+key)
  if job['status']!='running':break
  time.sleep(1)
 else:raise TimeoutError('Interface job exceeded deadline')
 print(json.dumps({'job_id':key,'status':job['status'],'completed':job['completed'],'results':[{k:r.get(k) for k in ('idea','error','duration_seconds')}|{'decision':r.get('computed',{}).get('decision'),'llm_status':r.get('llm',{}).get('status')} for r in job['results']]},indent=2))
 assert job['status']=='completed'
 for r in job['results']:assert r.get('computed',{}).get('decision')==EXPECTED[r['idea']],r
 if args.llm:
  assert job['results'][0]['llm']['status']=='validated',job['results'][0]['llm']

if __name__=='__main__':main()
