"""Run one real inference through authenticated HTTP; never print credentials."""
import argparse
import json
import time
from pathlib import Path
import requests
from .runtime import ROOT,save

def check(out,mode='personalized',idea='1.01',input_path=None):
    out=Path(out)
    if out.exists():raise FileExistsError('Use a new HTTP verification file')
    accounts=json.loads((ROOT/'lab/results/hardened-service/auth.json').read_text())['accounts']
    operator=next(a for a in accounts if a['role']=='operator')
    client=requests.Session();client.trust_env=False
    base='http://127.0.0.1:8005';headers={'Authorization':'Bearer '+operator['token']}
    rows=client.get(base+'/api/agents',headers=headers,timeout=10);rows.raise_for_status();rows=rows.json()
    p=next(r['example'] for r in rows if r['id']==idea)
    if input_path is not None:p=json.loads(Path(input_path).read_text(encoding='utf-8'))
    submitted=client.post(base+'/api/agent-run',headers=headers,json={'id':idea,'data':p,'mode':mode},timeout=10)
    submitted.raise_for_status();key=submitted.json()['job_id'];states=[];deadline=time.monotonic()+160
    while time.monotonic()<deadline:
        response=client.get(base+'/api/jobs/'+key,headers=headers,timeout=10);response.raise_for_status();job=response.json()
        states.append({'state':job['state'],'progress':job['progress']})
        if job['state'] in ('completed','failed','cancelled'):break
        time.sleep(3)
    else:raise TimeoutError('HTTP job did not finish; inspect stored job '+key)
    result={'job_id':key,'states':states,'job':job,'catalog_count':len(rows),'tokens_recorded':False,
        'mode':mode,'idea':idea,'scope':'Actual inference through authenticated API, not a second 31-model campaign'}
    save(out,result)
    r=(job.get('result',{}).get('results') or [{}])[0]
    return {'job_state':job['state'],'model_status':r.get('status'),'actual_responses':sum(x.get('execution_kind')=='real_ollama' and 'response' in x for x in job.get('result',{}).get('results',[])),
        'model_decision':r.get('proposal',{}).get('decision'),'specialist_decision':r.get('specialist',{}).get('computed',{}).get('decision'),
        'class_score':r.get('specialist',{}).get('computed',{}).get('data',{}).get('class_score'),
        'decision_owner':r.get('decision_owner'),'profile_version':r.get('profile_version'),
        'issues':r.get('verification',{}).get('issues')}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);parser.add_argument('--mode',choices=['personalized','legacy','comparison'],default='personalized');parser.add_argument('--idea',default='1.01');parser.add_argument('--input');args=parser.parse_args();print(json.dumps(check(args.out,args.mode,args.idea,args.input)))
