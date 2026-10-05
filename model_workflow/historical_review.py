"""Reassess old traces as new derived evidence, never modify original traces."""
import argparse
import json
from pathlib import Path
from .semantic import context,review
from .runtime import save

def assess(source,out):
    source=Path(source);out=Path(out)
    if out.exists():raise FileExistsError('New derived evidence directory required')
    out.mkdir(parents=True);rows=[]
    for file in sorted((source/'models_results').glob('*.json')):
        r=json.loads(file.read_text());aid=r['idea']
        if not r.get('proposal') or not r.get('specialist'):continue
        p=json.loads(r['request']['messages'][0]['content'])['observations']['input']
        if 'excerpt' in p:continue
        checks=review(aid,p,r['specialist'],r['proposal'],context(aid,p,r['specialist']),r['evidence_id'],False)
        row={'idea':aid,'original_file':str(file),'original_decision':r['proposal']['decision'],
             'verification':checks,'historical_no_claims':True,'derived_review_not_new_model_execution':True}
        save(out/(aid+'.json'),row);rows.append(row)
    summary={'reviewed':len(rows),'semantic_issues':sum(bool(r['verification']['issues']) for r in rows),
       'issues_by_idea':{r['idea']:r['verification']['issues'] for r in rows if r['verification']['issues']},
       'scope':'Targeted retrospective checks; original traces preserved; no new LLM calls'}
    save(out/'summary.json',summary);return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--out',required=True);a=p.parse_args();print(json.dumps(assess(a.source,a.out),ensure_ascii=False,indent=2))
