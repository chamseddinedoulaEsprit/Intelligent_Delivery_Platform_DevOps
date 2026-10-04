"""Frozen related-family diagnostic instances; labels stay outside read-only views."""
import argparse
import hashlib
import json
from pathlib import Path
from .store import utc,clean
from .llm import diagnose,fingerprint
from lab.agent import ReadOnlyTools,diagnose as deterministic
from lab.evidence_campaign import flask,logs

ROOT=Path(__file__).resolve().parents[1]
PLAN=[('redis-index-42','configuration','redis-db-index'),('handler-key','code','handler-source-error'),
      ('healthy-post','none','queue-contract-double'),('masked-handler','unknown','handler-source-error')]

def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(clean(value),indent=2,ensure_ascii=False),encoding='utf-8')

def prepare(out):
    out=Path(out)
    if out.exists():raise FileExistsError('Use a new campaign; never overwrite evidence')
    out.mkdir(parents=True)
    save(out/'criteria-before-probes.json',{'created_at':utc(),'plan':PLAN,'prompt':fingerprint(),
      'budget':4,'timeout':150,'policies':['baseline','agent','adaptive','fixed'],
      'criteria':'Correct category and validated references/schema for LLM; causal validity requires separate human review',
      'scope':'New controlled variants of known families. No independent production test claim.'})
    queue="class Queue:\n    def rpush(self,key,value):return 1\napp.get_redis=lambda:Queue()"
    baseline=flask(queue)
    failing=flask("def faulty_adapter():\n    raise KeyError('missing parser field in controlled adapter')\napp.get_redis=faulty_adapter")
    restored=flask(queue)
    save(out/'controlled-reproduction.json',{'baseline':baseline,'candidate':failing,'restored':restored,
      'scope':'Controlled adapter mutation on disposable containers, not a real repository commit bisection',
      'mutation_sha256':hashlib.sha256(b"raise KeyError('missing parser field in controlled adapter')").hexdigest(),
      'restoration_verified':baseline['returncode']==0 and failing['returncode']==1 and restored['returncode']==0,
      'causality_scope':'Only the explicitly injected adapter mutation and scoped POST response; no arbitrary commit confirmed'})
    redis=flask("from redis import Redis\napp.get_redis=lambda:Redis(host='redis',db=42,socket_timeout=2)")
    records={'redis-index-42':redis,'handler-key':failing,'healthy-post':baseline}
    references=[]
    for name,expected,family in PLAN:
        view=out/'views'/name
        values={'initial.json':{'run_id':name,'decision_at':utc(),'pipeline_status':'passed' if expected=='none' else 'failed',
                               'application_status':'passed' if expected=='none' else 'failed'}}
        if name in records:
            record=records[name];save(out/'executions'/(name+'.json'),record)
            values['run_logs.json']=logs(record,'application')
            values['services.json']={'status':'observed','http_status':200 if expected=='none' else 500,
                'scope':'Disposable Flask POST; queue double for handler cases, actual Redis for db-index case'}
            if name=='redis-index-42':
                values['git_changes.json']={'status':'observed','patch':'Scoped Redis db override 0 -> 42',
                    'configuration_changes':[{'path':'/services/vote/redis/db','before':0,'after':42}]}
            elif name=='handler-key':
                values['git_changes.json']={'status':'observed','patch':"get_redis adapter now raises KeyError('missing parser field in controlled adapter')",
                    'configuration_changes':[],'controlled_reproduction':'Baseline POST 200; adapter mutation POST 500; adapter restored POST 200'}
            valid=record['returncode']==(0 if expected=='none' else 1)
        else:
            values['run_logs.json']={'status':'observed','entries':[{'stage':'application','result':'failed',
               'stderr':'HTTP 500. Correlated exception, config, source and service state unavailable.', 'observed_at':utc()}]}
            valid=failing['returncode']==1
        for file in set(ReadOnlyTools.FILES.values())|{'initial.json'}:
            save(view/file,values.get(file,{'status':'missing','reason':'Not collected for this scope'}))
        references.append({'name':name,'expected':expected,'family':family,'probe_valid':valid,
                           'origin':'evidence_transformation' if name=='masked-handler' else 'executed_container_probe'})
    files=list((out/'views').rglob('*.json'))+[ROOT/'platform_lab/llm.py',ROOT/'platform_lab/comparison.py']
    save(out/'manifest.json',{'frozen_at':utc(),'references':references,'prompt':fingerprint(),
       'hashes':{str(p.resolve().relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
       'families':len({x['family'] for x in references}),'repetitions':1,'human_reviewed':False})
    return {'prepared':len(references),'valid_probes':sum(r['probe_valid'] for r in references)}

def run(out):
    out=Path(out);manifest=json.loads((out/'manifest.json').read_text())
    for name,h in manifest['hashes'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=h:raise ValueError('Frozen source changed: '+name)
    rows=[]
    for ref in manifest['references']:
        for policy in ('baseline','agent','adaptive','fixed'):
            destination=out/'diagnostics'/ref['name']/(policy+'.json')
            if destination.exists():result=json.loads(destination.read_text())
            else:
                print(ref['name']+' '+policy,flush=True)
                result=deterministic(out/'views'/ref['name'],policy) if policy in ('baseline','agent') else diagnose(out/'views'/ref['name'],policy)
                save(destination,result)
            output=result.get('output',{})
            category=result.get('proposed_category') if policy in ('baseline','agent') else output.get('category')
            valid=policy in ('baseline','agent') or result.get('status')=='validated'
            row={'case':ref['name'],'family':ref['family'],'policy':policy,'expected':ref['expected'],'category':category,
                 'protocol_valid':valid,'correct':bool(ref['probe_valid'] and valid and category==ref['expected']),
                 'duration_seconds':result.get('duration_seconds'),'status':result.get('status','executed')}
            rows.append(row);print(json.dumps(row),flush=True)
    summary={'cases':len(manifest['references']),'families':manifest['families'],'rows':rows,
        'by_policy':{p:{'executed':sum(r['policy']==p for r in rows),'correct':sum(r['policy']==p and r['correct'] for r in rows),
          'protocol_valid':sum(r['policy']==p and r['protocol_valid'] for r in rows)} for p in ('baseline','agent','adaptive','fixed')},
        'human_usefulness_measured':False,'production_generalization':False}
    save(out/'evaluation.json',summary);return summary

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);p.add_argument('--out',required=True)
    a=p.parse_args();print(json.dumps((prepare if a.action=='prepare' else run)(a.out),indent=2))
if __name__=='__main__':main()
