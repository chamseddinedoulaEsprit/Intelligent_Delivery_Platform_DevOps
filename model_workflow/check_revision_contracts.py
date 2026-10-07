"""Validate controlled contracts across freshly executed synthetic tool cases."""
import argparse
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from .idea_revisions import REVISIONS,contract
from .semantic import context
from .runtime import ROOT,save

def run(root,out=None):
    root=Path(root)
    source=json.loads((ROOT/'lab/results/review-v2-20261005/final01/cases.json').read_text())
    inputs={c['id']:c['input'] for c in source}
    rows=json.loads((root/'functional01/results.json').read_text())['rows']
    checks=[]
    for row in rows:
        aid=row['idea'];calculation=row['calculation']
        if aid not in REVISIONS or 'computed' not in calculation:continue
        e=context(aid,inputs[row['case']],calculation)
        schema={'type':'object','properties':{'decision':{'type':'string'},'reason':{'type':'string','maxLength':500},
            'next_check':{'type':'string','maxLength':240},'claims':{'type':'array'}},'required':['decision','reason','next_check','claims']}
        metadata=contract(aid,calculation,e,schema)
        value={}
        for field in ('decision','reason','next_check'):
            value[field]=schema['properties'][field].get('enum',[calculation['computed']['decision'] if field=='decision' else 'Revue humaine requise.'])[0]
        item=schema['properties']['claims'].get('items')
        value['claims']=[{key:definition['enum'][0] for key,definition in item['properties'].items()}] if item else []
        errors=[x.message for x in Draft202012Validator(schema).iter_errors(value)]
        checks.append({'case':row['case'],'passed':not errors,'errors':errors,'metadata':metadata})
    out=Path(out) if out else root/'revision-contracts.json'
    if out.exists():raise FileExistsError('Result already exists')
    result={'cases':len(checks),'passed':sum(r['passed'] for r in checks),'rows':checks,'llm_calls':0,
        'scope':'Schema/domain validation on synthetic cases; does not validate natural-language truth or model responses'}
    save(out,result);print(json.dumps({'cases':result['cases'],'passed':result['passed'],'failures':[r for r in checks if not r['passed']]}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out');a=p.parse_args();run(a.root,a.out)
