"""Sequential authenticated HTTP checks with retained per-idea responses."""
import argparse
import hashlib
import json
from pathlib import Path
import requests
from delivery_agents.catalog import SPECS
from .interface_check import check
from .runtime import ROOT,save
from platform_lab.store import utc

def run(out,ideas=None):
    out=Path(out)
    ids=ideas or sorted(SPECS)
    client=requests.Session();client.trust_env=False
    client.get('http://127.0.0.1:8005/health/live',timeout=10).raise_for_status()
    client.get('http://127.0.0.1:11434/api/version',timeout=10).raise_for_status()
    out.mkdir(parents=True,exist_ok=True)
    manifest=out/'manifest.json'
    files=['review_v21.py','score_review.py','interface_check.py','check_all_ideas.py','idea_revisions.py']
    version={f:hashlib.sha256((ROOT/'model_workflow'/f).read_bytes()).hexdigest() for f in files}
    if manifest.exists():
        frozen=json.loads(manifest.read_text())
        if frozen['ideas']!=ids or frozen['code_sha256']!=version:raise ValueError('Campaign changed; use a new directory')
    else:save(manifest,{'created_at':utc(),'ideas':ids,'code_sha256':version,'scope':'One preloaded local case per idea; not production validation','attempts_per_case':1})
    rows=[]
    for aid in ids:
        dest=out/(aid+'.json')
        if not dest.exists():
            print('Executing '+aid,flush=True)
            try:check(dest,idea=aid)
            except Exception as exc:save(dest,{'idea':aid,'runner_error':str(exc)})
        d=json.loads(dest.read_text())
        r=(d.get('job',{}).get('result',{}).get('results') or [{}])[0]
        v=r.get('verification',{})
        row={'idea':aid,'state':d.get('job',{}).get('state'),'status':r.get('status'),
            'decision':r.get('proposal',{}).get('decision'),'computed':r.get('specialist',{}).get('computed',{}).get('decision'),
            'agreement':v.get('decision_agreement'),'issues':v.get('issues',[]),'language':v.get('language'),
            'profile_version':r.get('profile_version'),'execution_kind':r.get('execution_kind'),
            'error':d.get('runner_error') or r.get('error'),'reason':r.get('proposal',{}).get('reason'),
            'next_check':r.get('proposal',{}).get('next_check'),'human_review':'pending'}
        rows.append(row);save(out/'summary.json',{'completed':len(rows),'total':len(ids),'rows':rows})
        print(json.dumps(row,ensure_ascii=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--ideas',nargs='+')
    a=p.parse_args();run(a.out,a.ideas)
