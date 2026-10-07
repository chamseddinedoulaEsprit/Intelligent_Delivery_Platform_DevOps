"""Retained real Llama checks for risk rules; synthetic data, no actuators."""
import argparse
import copy
import json
from pathlib import Path
from platform_lab.tools import execute
from .review_v21 import propose
from .runtime import ROOT, save

def run(out,only=None):
    out=Path(out)
    if out.exists():raise FileExistsError('New result directory required')
    out.mkdir(parents=True)
    cases=json.loads((ROOT/'lab/results/review-v2-20261005/final01/cases.json').read_text())
    base=next(c['input'] for c in cases if c['id']=='2.01-nominal')
    variants=[]
    for name,expected in [('bounded','bounded'),('destructive','high'),('irreversible','high'),('failed_check','high'),('unknown_check','unknown'),('missing_action','needs_data')]:
        p=copy.deepcopy(base)
        if name=='destructive':p['action']['destructive']=True
        if name=='irreversible':p['action']['reversible']=False
        if name=='failed_check':p['checks']['restoration_test']=False
        if name=='unknown_check':p['checks']['backup']=None
        if name=='missing_action':p.pop('action')
        if only is None or name==only:variants.append({'name':name,'input':p,'expected_decision':expected})
    save(out/'cases.json',variants) # Freeze inputs before inference.
    summaries=[]
    for case in variants:
        computed=execute('2.01',case['input'])
        r=propose('2.01',case['input'],computed,{'kind':'fictional_evaluation_case'})
        save(out/(case['name']+'.json'),r)
        s={'case':case['name'],'expected':case['expected_decision'],
           'decision':r.get('proposal',{}).get('decision'),'status':r['status'],
           'issues':r.get('verification',{}).get('issues'),
           'passed':r.get('proposal',{}).get('decision')==case['expected_decision'] and r['status']=='review_required'}
        summaries.append(s);print(json.dumps(s),flush=True)
    save(out/'summary.json',{'synthetic_cases':True,'no_actions_executed':True,'results':summaries,
        'passed':sum(s['passed'] for s in summaries),'total':len(summaries),
        'scope':'Functional prompt checks, not statistical or business validation'})

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True)
    parser.add_argument('--only',choices=['bounded','destructive','irreversible','failed_check','unknown_check','missing_action'])
    args=parser.parse_args();run(args.out,args.only)
