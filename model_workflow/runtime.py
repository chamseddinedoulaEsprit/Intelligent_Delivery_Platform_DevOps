import argparse
import copy
import hashlib
import json
import threading
import time
import uuid
from pathlib import Path
from jsonschema import Draft202012Validator
from lab.llm import OllamaClient
from lab.evidence_campaign import flask
from delivery_agents.catalog import SPECS
from delivery_agents.operations import FEATURES
from delivery_agents.validation import canonical,digest
from platform_lab.tools import execute,example
from platform_lab.contracts import DECISIONS
from platform_lab.models import Registry
from platform_lab.store import Store,utc,clean
from platform_lab.laboratory import collect
from .profiles import profile,install

ROOT=Path(__file__).resolve().parents[1]
LOCK=threading.Lock()
ORDER=['1.02','3.02','1.04','3.06','3.03','3.04','3.05','3.12','3.01',
       '4.01','4.05','4.09','1.01','1.03','1.07','1.09','2.03','2.02','1.08',
       '2.01','2.09','2.04','2.08','2.06','2.07','2.11','2.14','4.02','4.10','4.03','4.04']
PHASE={aid:('simulation_before_pipeline' if aid in ('1.02','3.02') else 'simulation_tests_and_preflight' if aid.startswith('3.') or aid=='1.04'
    else 'delivery_forecast' if aid in ('4.01','4.05','4.09') else 'remediation_review' if aid in ('1.08','2.01','2.09','2.04','2.08','2.06','2.07')
    else 'feedback_and_visibility' if aid in ('2.11','2.14') or aid.startswith('4.') else 'incident_diagnosis') for aid in ORDER}
LINKS={'2.03':['1.01'],'2.02':['1.01','2.03'],'1.08':['1.07'],'2.08':['2.01','2.09','2.04'],
       '2.07':['2.08'],'2.11':['2.08','2.07'],'2.14':['2.11'],'4.05':['4.01'],'4.10':['4.02']}

def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(clean(value),indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')

def prepare(out,progress=lambda *a:None):
    out=Path(out)
    if out.exists():raise FileExistsError('Use a new workflow directory; previous executions are preserved')
    out.mkdir(parents=True);identity=uuid.uuid4().hex;store=Store(out/'workflow.sqlite');registry=Registry(out/'models',store)
    progress('collecting','Collecte réelle : services, tests, couverture et trajet du vote')
    collected=collect(out/'docker')
    progress('probing','Probe Redis db=42 dans un conteneur jetable ; application principale intacte')
    failure=flask("from redis import Redis\napp.get_redis=lambda:Redis(host='redis',db=42,socket_timeout=2)")
    save(out/'redis-probe.json',failure)
    if failure['returncode']!=1 or 'DB index is out of range' not in failure['stderr']:raise RuntimeError('Controlled Redis evidence not established')
    available=utc();context={'run_id':identity,'attempt_id':'attempt-1','commit_id':'lab-redis-42','artifact_id':'scoped-probe','environment_id':'idp-voting-lab'}
    log={'id':'redis-error','text':failure['stderr'][-5000:],'available_at':failure['finished_at'],'observed_at':failure['finished_at'],**{k:context[k] for k in ('run_id','attempt_id','commit_id','artifact_id')}}
    inputs={aid:example(aid) for aid in SPECS};provenance={aid:{'kind':'fictional_presentation_fixture','real_fields':[],
         'simulated_fields':list(SPECS[aid].required),'scope':'Fictional input attached to a real laboratory workflow, not an observed incident history'} for aid in SPECS}
    for aid,p in inputs.items():p['decision_at']=available
    def actual(aid,p,real_fields,scope):
        p.update(decision_at=available,provenance='executed_lab_observation',_fixture=False,source_context=context)
        inputs[aid]=p;provenance[aid]={'kind':'executed_lab_observation','real_fields':real_fields,'simulated_fields':[], 'scope':scope}
    actual('1.01',{'logs':[log],'phase':'application'},['logs'],'Actual disposable Redis db=42 POST; main app remains healthy')
    actual('2.02',{'observations':[{'id':log['id'],'statement':log['text'],'observed_at':failure['finished_at'],
        'available_at':failure['finished_at']}],'hypotheses':['Redis database selection is outside configured database count; inspect setting.']},
        ['observations'],'Observed exception with a supplied unconfirmed hypothesis')
    provenance['2.02'].update(kind='mixed',simulated_fields=['hypotheses'])
    actual('2.03',{'logs':[log],'components':[{'location':'/services/vote/redis/db','signatures':['DB index is out of range'],
            'contradiction_signatures':['successful vote for db=42']}]},['logs'],'Component signatures are manually configured, not discovered autonomously')
    provenance['2.03'].update(kind='mixed',simulated_fields=['components'])
    actual('3.04',{'expected_config':{'probe_redis':{'host':'redis','db':0}},'observed_config':{'probe_redis':{'host':'redis','db':42}},
        'reference_version':'controlled-probe-v1'},['expected_config','observed_config'],'Executed probe settings, not drift in the running main Compose services')
    inputs['1.09'].update(commits=[{'id':'lab-redis-42','files':['vote/app.py'],'available_at':failure['finished_at']}],symptom_files=['vote/app.py'])
    provenance['1.09'].update(kind='mixed',scope='Real adapter override; lab candidate identifier, not a genuine commit bisect')
    restart=json.loads((out/'docker/isolated_restart_restoration.json').read_text());trial=identity+':restart'
    store.event(trial,'isolated_restart_restoration',restart,{}, {'scope':'executed_lab','source':'docker/isolated_restart_restoration.json'})
    inputs['2.07'].update(state={'redis':{'db':42}},changes=[{'path':'/redis/db','value':0}],assertions=[{'path':'/redis/db','equals':0}],runtime_trial_id=trial,decision_at=utc())
    provenance['2.07'].update(kind='mixed',real_fields=['runtime_trial_id'],scope='JSON correction simulated; independent disposable Redis restart actually executed')
    coverage=json.loads(json.loads((out/'docker/handler_tests_and_coverage.json').read_text())['stdout'])
    actual('3.06',{'commit_id':'lab-redis-42','coverage_commit_id':'lab-redis-42','covered_lines':{'vote/app.py':coverage['covered_lines']}},
        ['covered_lines'],'Coverage from executed healthy handler with queue double; actual changed executable-line diff missing, commit identity illustrative')
    provenance['3.06']['kind']='mixed';provenance['3.06']['simulated_fields']=['commit identity'];provenance['3.06']['missing_fields']=['changed_lines']
    actual('3.03',{},[],'Trivy/database not installed; no real scan available. Model must abstain.')
    provenance['3.03']['kind']='missing_real_source';provenance['3.03']['missing_fields']=['scan','policy']
    durations=json.loads((out/'docker/collection_durations.json').read_text())
    actual('4.04',{'period_start':failure['started_at'],'period_end':available,
        'runs':[{'id':identity,'pipeline_type':'redis_probe','status':'failed','duration_min':failure['duration_seconds']/60,
             'finished_at':failure['finished_at'],'available_at':available}]},['runs'],'One scoped container probe; no large-scale delivery statistics')
    inputs['2.14']['event']={'id':identity+'-workflow-audit','kind':'personalized_workflow','run_id':identity,'scope':'mixed_lab_data'}
    inputs['2.14'].update(_fixture=False,provenance='executed_lab_metadata')
    provenance['2.14'].update(kind='executed_lab_metadata',real_fields=['event'],simulated_fields=[],scope='Actual workflow metadata audit, not authentication of model truth')
    versions={}
    progress('training','Quatre baselines hors ligne sur historique fictif, avant leurs inférences')
    for aid in FEATURES:
        manifest=registry.train(aid,inputs[aid],allow_fixture=True);versions[aid]=manifest
        inputs[aid].update(model_version=manifest['version'],decision_at=utc())
    save(out/'offline-models.json',versions);save(out/'inputs.json',inputs);save(out/'provenance.json',provenance)
    plan={'workflow_id':identity,'prepared_at':utc(),'order':ORDER,'phases':PHASE,'links':LINKS,
       'profile_hashes':{aid:profile(aid)['profile_sha256'] for aid in SPECS},'input_digest':digest(inputs),
       'docker_collection':collected,'execution_mode':'Replay of CI phases around an executed Docker workflow; not a CI connector',
       'statistical_validation':False,'authorizes_execution':False}
    save(out/'plan.json',plan);return plan

def slim(value,limit=5000):
    """Explicitly bounded model view; original inputs remain in the campaign."""
    raw=canonical(value)
    if len(raw)<=limit:return value,False
    if isinstance(value,dict):
        answer={}
        for key,v in value.items():
            if isinstance(v,list):answer[key]=v[:3]
            elif isinstance(v,dict):answer[key]={k:vv for k,vv in list(v.items())[:8]}
            elif isinstance(v,str):answer[key]=v[:1500]
            else:answer[key]=v
        if len(canonical(answer))<=limit:return answer,True
    return {'excerpt':raw[:limit],'scope':'Bounded textual excerpt; excluded content is unavailable to model'},True

def propose(aid,p,calculation,provenance,upstream=None,client=None,timeout=120,budget=240):
    client=client or OllamaClient();prof=profile(aid);started=time.monotonic()
    input_view=copy.deepcopy(p);input_view.pop('history',None)
    raw_inputs,truncated_input=slim(input_view,4000);tool_data,truncated_tool=slim(calculation['computed']['data'],3500)
    evidence={'input':raw_inputs,'specialist_data':tool_data,'missing':calculation['computed']['required'],
       'provenance':provenance,'view_truncated':truncated_input or truncated_tool,'upstream_model_proposals':upstream or []}
    reference='E'+digest(evidence)[:16]
    schema={'type':'object','additionalProperties':False,'properties':{
        'decision':{'type':'string','enum':['needs_data',*DECISIONS[aid].split()]},
        'evidence_id':{'type':'string','enum':[reference]},
        'reason':{'type':'string','minLength':1,'maxLength':500},
        'next_check':{'type':'string','minLength':1,'maxLength':300}},'required':['decision','evidence_id','reason','next_check']}
    payload={'model':prof['alias'],'stream':False,'keep_alive':0,'format':schema,
        'options':{'temperature':0,'seed':42,'num_ctx':4096,'num_predict':budget},
        'messages':[{'role':'user','content':canonical({'evidence_id':reference,'observations':evidence,
            'task':'Produce your own advisory assessment. Do not output the idea name as decision. Describe a specific observed field or a precise missing field.'})}]}
    result={'idea':aid,'profile':prof['alias'],'profile_sha256':prof['profile_sha256'],'weights_fine_tuned':False,
       'execution_kind':'real_ollama' if isinstance(client,OllamaClient) else 'simulated_client','status':'running',
       'request':copy.deepcopy(payload),'evidence_id':reference,'source_scope':provenance['kind'],'authorizes_execution':False,
       'specialist':calculation,'proposal_from_model':True,'decision_forced_to_specialist':False}
    with LOCK:
        try:
            response=client.chat(payload,timeout)
            response.get('message',{}).pop('thinking',None);result['response']=response
            if response.get('done_reason')=='length':raise ValueError('Truncated response retained; no repair')
            value=json.loads(response['message']['content']);Draft202012Validator(schema).validate(value)
            result['proposal']=value
            agrees=value['decision']==calculation['computed']['decision'];result['agrees_with_specialist']=agrees
            result['status']='protocol_valid' if agrees else 'disagrees'
            result['human_review_required']=True
        except Exception as exc:result.update(status='blocked',error=str(exc),human_review_required=True)
    result['duration_seconds']=round(time.monotonic()-started,3);return result

def run(out,progress=lambda *a:None,cancel=lambda:False,ids=None,client=None):
    out=Path(out);plan=json.loads((out/'plan.json').read_text());inputs=json.loads((out/'inputs.json').read_text());provenance=json.loads((out/'provenance.json').read_text())
    if digest(inputs)!=plan['input_digest']:raise ValueError('Inputs changed after preparation')
    if any(profile(aid)['profile_sha256']!=h for aid,h in plan['profile_hashes'].items()):raise ValueError('Profiles changed after preparation')
    store=Store(out/'workflow.sqlite');registry=Registry(out/'models',store);results=[];byidea={};order=ids or plan['order']
    for aid in order:
        if cancel():break
        progress('model',aid+' · '+profile(aid)['name'],results)
        dest=out/'models_results'/(aid+'.json')
        if dest.exists():result=json.loads(dest.read_text())
        else:
            try:
                calculation=execute(aid,inputs[aid],store=store,registry=registry,audit_path=out/'audit.jsonl')
                upstream=[{'idea':key,'status':byidea[key]['status'],'proposal':byidea[key].get('proposal'),
                    'trust':'Unverified model suggestion, not observed fact'} for key in LINKS.get(aid,[]) if key in byidea]
                result=propose(aid,inputs[aid],calculation,provenance[aid],upstream,client=client)
            except Exception as exc:result={'idea':aid,'status':'blocked','error':str(exc),'authorizes_execution':False}
            result.update(phase=plan['phases'][aid],provenance=provenance[aid],executed_at=utc())
            save(dest,result)
        byidea[aid]=result;results.append(result);progress('completed_idea',aid+' · '+result['status'],results)
    summary={'workflow_id':plan['workflow_id'],'completed':len(results),'total':len(order),'results':results,
       'actual_model_attempts':sum(r.get('execution_kind')=='real_ollama' for r in results),
       'actual_model_responses':sum(r.get('execution_kind')=='real_ollama' and 'response' in r for r in results),
       'protocol_valid':sum(r.get('status') in ('protocol_valid','disagrees') for r in results),
       'agrees':sum(r.get('agrees_with_specialist') is True for r in results),
       'blocked':sum(r.get('status')=='blocked' for r in results),'cancelled':cancel(),
       'weights_fine_tuned':False,'production_validated':False,'simulation_completed':len(results)==len(order),
       'pipeline':plan['docker_collection'],'authorizes_execution':False}
    save(out/'report.json',summary);return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);p.add_argument('--out',required=True);a=p.parse_args()
    callback=lambda stage,message,*args:print(stage+' '+message,flush=True)
    answer=prepare(a.out,callback) if a.action=='prepare' else run(a.out,callback)
    print(json.dumps({k:v for k,v in answer.items() if k!='results'},indent=2))
