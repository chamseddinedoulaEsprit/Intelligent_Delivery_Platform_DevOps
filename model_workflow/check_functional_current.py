"""Fresh execution of archived synthetic cases; no archived result is reused."""
import argparse
import json
from pathlib import Path
from platform_lab.tools import execute
from platform_lab.store import Store
from platform_lab.models import Registry
from .runtime import ROOT,save

def run(out):
    out=Path(out)
    if out.exists():raise FileExistsError('New directory required')
    out.mkdir(parents=True)
    source=ROOT/'lab/results/review-v2-20261005/final01'
    cases=json.loads((source/'cases.json').read_text())
    registry=Registry(source/'models',Store(source/'registry.sqlite'))
    rows=[]
    for case in cases:
        store=Store(out/'state'/(case['id']+'.sqlite'))
        try:
            calculation=execute(case['idea'],case['input'],store=store,registry=registry,audit_path=out/'audit'/(case['id']+'.jsonl'))
            actual=calculation['computed']['decision'];data=calculation['computed']['data']
            fields=all((len(data.get('diff',[])) if k=='diff_count' else data.get(k))==v for k,v in case['expected_data'].items())
        except Exception as exc:calculation={'error':str(exc)};actual='error';fields=True
        rows.append({'case':case['id'],'idea':case['idea'],'kind':case['kind'],'actual':actual,
            'expected':case['expected_decision'],'passed':actual==case['expected_decision'] and fields,'calculation':calculation})
    report={'cases':len(rows),'passed':sum(r['passed'] for r in rows),'rows':rows,
        'case_origin':str(source.relative_to(ROOT)),'synthetic':True,'new_llm_calls':0,'scope':'Fresh tool execution on archived inputs, no statistical generalization claim'}
    save(out/'results.json',report)
    print(json.dumps({'cases':report['cases'],'passed':report['passed'],'failures':[r['case'] for r in rows if not r['passed']]}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);run(p.parse_args().out)
