"""Explicit synthetic smoke tests for the four bounded BO profiles."""
import json,re,time,hashlib
from supervisor.model_routing import validate_local_ollama_endpoint
from datetime import datetime,timezone
from django.conf import settings
from jsonschema import validate
from lab.llm import OllamaClient
from explainer_core.llm_client import parse_object
from .catalog import profiles

def probe(infer=False):
    client=OllamaClient('http://127.0.0.1:11434')
    configured=profiles()
    models={role:p['model'] for role,p in configured.items()}
    result={'checked_at':datetime.now(timezone.utc).isoformat(),'models':models,'profiles':{},'inference_scope':'synthetic capability ordering, not task accuracy','adapter_status':'model tags are recorded as configured; fine-tuning quality is not inferred from a tag'}
    try:
        tags=client.request('/api/tags',timeout=3)
        available={m.get('name'):m for m in tags.get('models',[])}
        result['installed_models']={role:model in available for role,model in models.items()}
        result['installed']=all(result['installed_models'].values())
        result['metadata']={role:available.get(model) for role,model in models.items() if model in available}
        result['loaded_before']=client.request('/api/ps',timeout=3)
        if infer:
            for role,p in configured.items():
                model=p['model']
                if model not in available:
                    result['profiles'][role]={'status':'NOT_INSTALLED','actual_inference':False,'model':model}
                    continue
                allowed=p['capabilities'];schema={'type':'object','additionalProperties':False,'required':['order','evidence_ids'],'properties':{'order':{'type':'array','items':{'enum':allowed},'minItems':1,'maxItems':4,'uniqueItems':True},'evidence_ids':{'type':'array','items':{'enum':['DEMO-E1']},'minItems':1,'maxItems':1}}}
                start=time.monotonic()
                try:
                    response=client.chat({'model':model,'stream':False,'format':schema,'keep_alive':'5m','options':{'temperature':0,'seed':42,'num_ctx':2048,'num_predict':160},'messages':[{'role':'system','content':p['system']},{'role':'user','content':json.dumps({'task':'Order supplied capabilities for a synthetic validation demonstration.','allowed':allowed,'evidence_ids':['DEMO-E1']})}]},30)
                    raw=response['message']['content'];parsed=parse_object(raw);validate(parsed,schema)
                    result['profiles'][role]={'status':'PASS','actual_inference':True,'model':model,'output':parsed,'raw_sha256':hashlib.sha256(raw.encode()).hexdigest(),'latency_s':round(time.monotonic()-start,3),'eval_count':response.get('eval_count'),'eval_duration':response.get('eval_duration')}
                except Exception:
                    result['profiles'][role]={'status':'FAIL','actual_inference':False,'model':model,'reason':'inference_unavailable_or_invalid','latency_s':round(time.monotonic()-start,3)}
        result['loaded_after']=client.request('/api/ps',timeout=3)
    except Exception:result['installed']=False;result['installed_models']={role:False for role in models};result['reason']='local_ollama_unavailable'
    path=settings.RUNTIME/'lab-model-status.json';path.write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result

from supervisor.guardrails import check_text  # Shared with the Supervisor Response Evaluator.

STATE_FR={'COMPLETED':'résultat calculé et vérifié','PARTIAL':'résultat partiel, des preuves manquent',
    'WAITING_DATA':'données insuffisantes, aucun résultat produit'}
SKIP_KEYS=('sha','model','log','excerpt','text','limitation','calibration','evidence')

def _fact_items(value,limit=6):
    """Up to `limit` 'key = value' strings copied verbatim from the engine facts (one nested level)."""
    items=[]
    def add(key,item):
        if len(items)>=limit or any(s in key.lower() for s in SKIP_KEYS):return
        if isinstance(item,bool) or item is None:items.append(f'{key} = {str(item).lower()}')
        elif isinstance(item,(int,float)):items.append(f'{key} = {item}')
        elif isinstance(item,str) and len(item)<=60:items.append(f'{key} = {item}')
        # No derived count (it would be a number absent from the facts): only empty / not empty.
        elif isinstance(item,list):items.append(f'{key} = {"vide" if not item else "non vide (voir le détail)"}')
    for key,item in (value.items() if isinstance(value,dict) else []):
        if isinstance(item,dict):
            for sub,subitem in item.items():add(f'{key}.{sub}',subitem)
        else:add(key,item)
    return items

def deterministic_explanation(meta,state,result):
    """Fallback that cannot contradict the engine: every value is copied from the result, nothing inferred."""
    decision=result.get('decision') or result.get('status') or 'inconnue'
    facts=result.get('facts',result.get('data',{}))
    items=_fact_items(facts)
    text=(f'Explication déterministe (modèle refusé ou indisponible) : {STATE_FR.get(state,state)} ; '
        f'décision du moteur « {decision} ».')
    if items:text+=' Faits : '+' ; '.join(items)+'.'
    return text+f' Limite connue : {meta["limitation"]} Revue humaine recommandée.'

def generate_explanation(idea,scenario_label,state,result,*,client=None):
    """Advisory French wording of an already computed result. Never changes the result."""
    from .catalog import IDEAS
    meta=IDEAS[idea];p=profiles()[meta['role']]
    facts=json.dumps({'idea':idea,'title':meta['title'],'scenario':scenario_label,'state':state,
        'decision':result.get('decision') or result.get('status'),'facts':result.get('facts',result.get('data',{})),
        'analysis':result.get('analysis',{}),'missing':result.get('missing',[]),'limitation':meta['limitation']},
        ensure_ascii=False,sort_keys=True)[:4000]
    schema={'type':'object','additionalProperties':False,'required':['explanation'],
        'properties':{'explanation':{'type':'string','minLength':20,'maxLength':700}}}
    system=(p['system']+' Explique en français, en 2 phrases courtes (400 caractères maximum), ce que montre ce résultat déjà calculé '
        'par le moteur déterministe. Utilise uniquement les faits fournis. Ne propose aucune commande, '
        'n’affirme aucune cause confirmée et rappelle qu’une revue humaine est nécessaire.')
    out={'stage':'LLM EXPLANATION','model':p['model'],'profile':p['profile_id'],'authorizes_execution':False}
    start=time.monotonic()
    messages=[{'role':'system','content':system},{'role':'user','content':facts}]
    attempts=[]
    try:
        client=client or OllamaClient(validate_local_ollama_endpoint())
        for attempt in (1,2):  # Spec 12: at most one automatic revision, never a loop.
            response=client.chat({'model':p['model'],'stream':False,'format':schema,'keep_alive':'5m',
                'options':{'temperature':0,'seed':42,'num_ctx':4096,'num_predict':300},'messages':messages},60)
            raw=response['message']['content'];text=parse_object(raw)['explanation'].strip()
            validate({'explanation':text},schema)
            violations=check_text(text,facts,structured=result,identifiers=(idea,))  # Text + structural checks (v2); the idea number is a name, not a value.
            attempts.append({'attempt':attempt,'violations':violations,'raw_sha256':hashlib.sha256(raw.encode()).hexdigest()})
            if not violations:
                out.update(status='SUCCEEDED',detail=text,raw_sha256=attempts[-1]['raw_sha256'],
                    evaluation='ACCEPTED' if attempt==1 else 'ACCEPTED_AFTER_REVISION')
                break
            if attempt==1:
                # Targeted correction: only the violations, the same facts and the same schema.
                messages=messages+[{'role':'assistant','content':raw},{'role':'user','content':
                    'Corrige ta réponse. Violations détectées : '+', '.join(violations)+'. '
                    'Utilise uniquement les nombres présents dans les faits fournis, aucune cause affirmée, '
                    'aucune commande. Même schéma JSON.'}]
        else:
            out.update(status='DETERMINISTIC',evaluation='BLOCKED_AFTER_REVISION',
                refused_violations=attempts[-1]['violations'],detail=deterministic_explanation(meta,state,result))
    except Exception as exc:
        out.update(status='DETERMINISTIC',evaluation='MODEL_UNAVAILABLE_OR_INVALID',
            model_error=type(exc).__name__,detail=deterministic_explanation(meta,state,result))
    out['attempts']=attempts
    out['latency_s']=round(time.monotonic()-start,3)
    return out

def snapshot():
    path=settings.RUNTIME/'lab-model-status.json'
    if path.exists():
        saved=json.loads(path.read_text())
        if saved.get('models')=={role:p['model'] for role,p in profiles().items()}:return saved
    return {'installed':None,'models':{role:p['model'] for role,p in profiles().items()},'reason':'not_checked_for_current_profiles','profiles':{}}
