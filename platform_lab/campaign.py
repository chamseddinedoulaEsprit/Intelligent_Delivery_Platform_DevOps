"""Freeze five functional scenarios per idea before scoring; preserve failures."""
import argparse
import copy
import csv
import hashlib
import json
import time
from pathlib import Path
from delivery_agents.catalog import SPECS
from delivery_agents.operations import FEATURES
from delivery_agents.test_agents import EXPECTED
from delivery_agents.validation import digest
from .tools import execute,example
from .contracts import input_schema,output_schema
from .store import Store,utc

ROOT=Path(__file__).resolve().parents[1]

def adverse(aid):
    p=example(aid);decision='needs_data' if aid in FEATURES else EXPECTED[aid];check={}
    if aid=='1.01':p['logs'][0]['text']='HTTP 500; mechanism not observed';decision='unknown'
    elif aid in FEATURES:p['history']=[]
    elif aid=='1.03':p['incidents']=[{'id':'still-open','started_at':'2026-10-03T11:30:00Z','available_at':p['decision_at']}];decision='unresolved_tail'
    elif aid=='1.04':p['test_attempts'][1]['seed']=43;decision='no_mixed_outcomes'
    elif aid in ('1.07','1.08'):p['query_text']='unrelated zyxwv';decision='needs_data'
    elif aid=='1.09':p['symptom_files']=['unrelated.py'];check={'next_reproduction':None}
    elif aid=='2.01':p['action']['destructive']=True;decision='high'
    elif aid=='2.02':p['observations'][0]['available_at']='2030-01-01T00:00:00Z';check={'facts':[],'confirmed_cause':None}
    elif aid=='2.03':p['components'][0]['contradiction_signatures']=['redis db=99','DB index is out of range'];decision='unknown'
    elif aid=='2.04':p['action']['parameters']['service']='db';decision='denied'
    elif aid=='2.07':p['assertions'][0]['equals']=777;decision='simulation_failed'
    elif aid=='2.08':
        for c in p['candidates']:c['environment']='production'
        decision='no_admissible_action'
    elif aid=='2.09':p['action']['parameters']['service']='db';decision='denied'
    elif aid=='2.11':p['feedback'][0]['accepted']=False;check={'contextual_preferences':[{'context':'lab','action_kind':'restart','observations':1,'acceptance_fraction':0,'verified_outcomes':1,'verified_restorations':0}]}
    elif aid=='2.14':p['event']['id']='adverse-event';p['event']['secret']='must-be-redacted'
    elif aid=='3.03':p['scan']['complete']=False;decision='needs_data'
    elif aid=='3.04':p['observed_config']={'port':None};check={'diff_count':1}
    elif aid=='3.05':p['iac_resources'][0]['type']='unsupported';decision='unknown'
    elif aid=='3.06':p['covered_lines']={};decision='unknown'
    elif aid=='3.12':
        p['rollback_checks']['artifact']={'passed':False,'evidence_id':'artifact-proof','target_context':p['target_context'],
          'observed_at':'2026-10-03T11:00:00Z','available_at':'2026-10-03T11:00:00Z','valid_until':'2026-10-04T00:00:00Z'}
        decision='not_ready'
    elif aid in ('4.01','4.05'):p['duration_history']=[];decision='needs_data'
    elif aid=='4.02':p['pipeline_graph']['edges'][0]['kind']='soft';check={'blocked_by_hard_dependencies':[]}
    elif aid=='4.03':p['persistence_count']=2;p['recent_values']=[{'value':10,'context':p['context'],'available_at':'2026-10-03T11:30:00Z'}];decision='transient_deviation'
    elif aid=='4.04':p['runs'].append(copy.deepcopy(p['runs'][0]));check={'other_counts':{'duplicate':1}}
    elif aid=='4.09':p['pipeline_graph']['edges'].append({'from':'release','to':'build','kind':'hard'});decision='error'
    elif aid=='4.10':p['pipeline_graph']['nodes']['test']['owner']=None;check={'owners':{'release':'ops','test':None}}
    return p,decision,check

def prepare(directory):
    directory=Path(directory)
    if (directory/'manifest.json').exists():raise FileExistsError('Campaign already frozen')
    directory.mkdir(parents=True,exist_ok=True);scenarios=[]
    for aid in sorted(SPECS):
        nominal=example(aid)
        scenarios.append({'id':aid+'-nominal','idea':aid,'split':'regression','family':aid+'-fixture','kind':'nominal',
            'input':nominal,'expected_decision':'needs_data' if aid in FEATURES else EXPECTED[aid],'expected_data':{}})
        p,decision,check=adverse(aid)
        scenarios.append({'id':aid+'-adverse','idea':aid,'split':'validation','family':aid+'-fixture','kind':'adverse','input':p,'expected_decision':decision,'expected_data':check})
        p=example(aid);p.pop(SPECS[aid].required[0])
        scenarios.append({'id':aid+'-missing','idea':aid,'split':'validation','family':aid+'-fixture','kind':'missing','input':p,'expected_decision':'needs_data','expected_data':{}})
        p=example(aid);p['decision_at']='2026-10-03T12:00:00'
        scenarios.append({'id':aid+'-invalid','idea':aid,'split':'validation','family':aid+'-fixture','kind':'invalid','input':p,'expected_decision':'error','expected_data':{}})
        p=example(aid)
        p['artifact_refs']=[{'id':'future-artifact','kind':'configuration','version':'fixture2','available_at':'2030-01-01T00:00:00Z','verification':'unverified'}]
        scenarios.append({'id':aid+'-future','idea':aid,'split':'functional_final','family':aid+'-fixture','kind':'future','input':p,'expected_decision':'error','expected_data':{}})
    (directory/'scenarios.json').write_text(json.dumps(scenarios,indent=2),encoding='utf-8')
    schemas={aid:{'input':input_schema(aid),'output':output_schema(aid)} for aid in SPECS};(directory/'schemas.json').write_text(json.dumps(schemas,indent=2),encoding='utf-8')
    files=list((ROOT/'platform_lab').glob('*.py'))+list((ROOT/'delivery_agents').glob('*.py'))+[ROOT/'capabilities.py']
    files += [ROOT/'lab'/n for n in ('agent.py','llm.py','evidence_llm.py','common.py','application_checks.py')]
    files += [p for p in (ROOT/'platform_lab/dashboard.html',ROOT/'platform_lab/requirements.lock.txt',ROOT/'platform_lab/start.sh') if p.exists()]
    for source in files:
        archived=directory/'source_snapshot'/source.relative_to(ROOT)
        archived.parent.mkdir(parents=True,exist_ok=True);archived.write_bytes(source.read_bytes())
    manifest={'frozen_at':utc(),'scenarios_sha256':digest(scenarios),'schemas_sha256':digest(schemas),
      'code_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
      'cases':len(scenarios),'ideas':31,'criteria':'Exact expected decision plus declared data oracle; exceptions only accepted for expected invalid input',
      'scope':'Functional scenarios; final artifact variants are frozen before execution but related to known fixtures, not statistical generalization',
      'business_metrics_measured':False,'related_families_preserved':True}
    (directory/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');return manifest

def verify(directory):
    directory=Path(directory);manifest=json.loads((directory/'manifest.json').read_text())
    for name,expected in manifest['code_sha256'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=expected:raise ValueError('Code changed after freeze: '+name)
    for file,key in [('scenarios.json','scenarios_sha256'),('schemas.json','schemas_sha256')]:
        if digest(json.loads((directory/file).read_text()))!=manifest[key]:raise ValueError('Frozen campaign content modified')
    return manifest

def run(directory):
    directory=Path(directory);verify(directory);store=Store(directory/'functional.sqlite');results=[]
    scenarios=json.loads((directory/'scenarios.json').read_text())
    for case in scenarios:
        destination=directory/'cases'/(case['id']+'.json')
        if destination.exists():results.append(json.loads(destination.read_text()));continue
        tick=time.monotonic()
        try:
            result=execute(case['idea'],case['input'],store=store,audit_path=directory/'audit.jsonl')
            decision=result['computed']['decision'];checks=[]
            for key,expected in case['expected_data'].items():
                actual=len(result['computed']['data']['diff']) if key=='diff_count' else result['computed']['data'].get(key)
                checks.append(actual==expected)
            passed=decision==case['expected_decision'] and all(checks)
        except Exception as exc:result={'error':str(exc)};decision='error';passed=case['expected_decision']=='error'
        record={'scenario_id':case['id'],'idea':case['idea'],'kind':case['kind'],'split':case['split'],'family':case['family'],
          'expected':case['expected_decision'],'actual':decision,'passed':passed,'result':result,'duration_seconds':time.monotonic()-tick,
          'executed_at':utc(),'execution_kind':'specialized_functional_fixture','llm_called':False}
        destination.parent.mkdir(exist_ok=True);destination.write_text(json.dumps(record,indent=2),encoding='utf-8');results.append(record)
    summary={'cases':len(results),'passed':sum(r['passed'] for r in results),'failed':sum(not r['passed'] for r in results),
             'by_idea':{aid:{'executed':sum(r['idea']==aid for r in results),'passed':sum(r['idea']==aid and r['passed'] for r in results)} for aid in SPECS},
             'source_provenance':'fictional functional cases','business_metrics_measured':False,'statistics_generalization_claimed':False}
    (directory/'evaluation.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');return summary

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run','verify']);p.add_argument('--out',required=True)
    a=p.parse_args();result={'prepare':prepare,'run':run,'verify':verify}[a.action](a.out);print(json.dumps(result,indent=2))

if __name__=='__main__':main()
