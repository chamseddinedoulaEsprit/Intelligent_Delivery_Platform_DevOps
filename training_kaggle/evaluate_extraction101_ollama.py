"""Frozen exploratory zero-shot run. Train/val only; append-only raw artefacts."""
import argparse
import json
import time
from datetime import datetime,timezone
from pathlib import Path
from jsonschema import Draft202012Validator
from lab.llm import OllamaClient
from training_kaggle.extraction101_eval_common import load_dev,render,tokenizer_from_show,SCHEMA,SYSTEM,score,summary,sha,prompt_token_count

MODELS={'llama':('llama3.1:8b','46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e'),
        'qwen':('idp-qwen3-code-localization-base:q4_k_m','7d7065e8df3f81ac345cdaf143c700447882b2a14af79ce4aca1014ba640d112')}
OPTIONS={'temperature':0,'seed':42,'num_ctx':8192,'num_predict':512}
class TokenMismatchError(RuntimeError):pass
def guard(content,row):
    result={'json_ok':False,'schema_ok':False,'references_ok':False,'status':'rejected_by_guard','reason':None,'span':None}
    try:value=json.loads(content);result['json_ok']=True
    except (ValueError,TypeError):result['reason']='invalid_json';return result
    errors=list(Draft202012Validator(SCHEMA).iter_errors(value))
    if errors:result['reason']='invalid_schema';return result
    result['schema_ok']=True
    if value['status']=='abstain':
        if any(value[k] is not None for k in ('quote','start_line','end_line')):result['reason']='abstention_with_evidence';return result
        result.update(references_ok=True,status='model_abstained');return result
    text=row['input']['log']
    if value['quote'] is not None:
        if value['start_line'] is not None or value['end_line'] is not None:result['reason']='ambiguous_output_modes';return result
        quote=value['quote']
        if text.count(quote)!=1:result['reason']='quote_not_unique_or_absent';return result
        start=text.index(quote);span=(start,start+len(quote))
    else:
        from training_kaggle.extraction101_eval_common import line_span
        span=line_span(text,value['start_line'],value['end_line'])
        if span is None:result['reason']='line_reference_out_of_bounds';return result
    result.update(references_ok=True,status='candidate_accepted',span=list(span));return result
def payload(model,prompt,technical=False):
    return {'model':MODELS[model][0],'prompt':prompt,'raw':True,'stream':False,'think':False,'format':SCHEMA,
            'options':{**OPTIONS,**({'num_predict':1} if technical else {})},'keep_alive':'20m'}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--data',required=True);ap.add_argument('--artifacts',required=True)
    ap.add_argument('--base-url',default='http://127.0.0.1:11434');ap.add_argument('--preflight-only',action='store_true')
    ap.add_argument('--token-audit',default='token-lengths-v2.json')
    ap.add_argument('--technical-suffix',default='-v2')
    ap.add_argument('--only-model',choices=('llama','qwen'))
    ap.add_argument('--resume',action='store_true',help='Reuse completed records, never regenerate a completed case')
    args=ap.parse_args();out=Path(args.artifacts);dev,_=load_dev(args.data);rows=dev['val']+dev['train']
    audit=json.loads((out/args.token_audit).read_text(encoding='utf-8'));eligible={r['id']:r for r in audit['rows']}
    if audit['qwen_gguf_vs_official_mismatches']:raise ValueError('Tokenizer mismatch')
    client=OllamaClient(args.base_url);tags=client.request('/api/tags',timeout=10)
    for model,(tag,digest) in MODELS.items():
        actual=next((r for r in tags['models'] if r['name']==tag),None)
        if not actual or actual['digest']!=digest:raise ValueError('Model identity changed: '+model)
    for model in MODELS:
        if args.only_model and model!=args.only_model:continue
        tokencheck=out/(model+'-technical-token-check'+args.technical_suffix+'.json')
        if tokencheck.exists():
            check=json.loads(tokencheck.read_text(encoding='utf-8'))
            if not check.get('passed'):raise ValueError('Previous technical check failed: '+model)
        else:
            prompt=render(model,user='Technical tokenizer check only. There is no CI log. Use abstain.')
            tok=tokenizer_from_show(out/(model+'-show.json'));expected=prompt_token_count(tok,prompt,model)
            request=payload(model,prompt,technical=True);tick=time.perf_counter();check={'model':model,'request':request,'expected_prompt_tokens':expected,'cohort_case':False}
            try:
                response=client.request('/api/generate',request,timeout=180);check.update(response=response,wall_seconds=time.perf_counter()-tick,
                    passed=response.get('prompt_eval_count')==expected,loaded_models=client.request('/api/ps',timeout=10))
            except Exception as ex:check.update(error=str(ex),wall_seconds=time.perf_counter()-tick,passed=False)
            tokencheck.write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps({'technical':model,'passed':check['passed'],'expected':expected,
                               'actual':check.get('response',{}).get('prompt_eval_count'),'wall_seconds':check['wall_seconds']},ensure_ascii=True),flush=True)
            if not check['passed']:raise SystemExit('Technical tokenizer/transport check failed; no cohort inference permitted')
        # Preflight-only checks both models but scores no dataset rows.
        if args.preflight_only:continue
        records=out/'model-generations'/model;records.mkdir(parents=True,exist_ok=True)
        for i,row in enumerate(rows):
            path=records/(row['id']+'.json')
            if path.exists():
                if not args.resume:raise FileExistsError('Existing generation: explicit resume needed')
                continue
            entry={'id':row['id'],'project':row['project'],'original_partition':row['partition'],'model':model,
                   'model_tag':MODELS[model][0],'model_digest':MODELS[model][1],'timestamp_utc':datetime.now(timezone.utc).isoformat(),
                   'options':OPTIONS,'attempts':[],'status':'non_evaluable','metrics':score(row,None)}
            if eligible[row['id']]['joint_eligible']:
                for attempt in range(2):
                    request=payload(model,render(model,row,retry=attempt==1));tick=time.perf_counter()
                    evidence={'attempt':attempt+1,'request':request}
                    try:
                        response=client.request('/api/generate',request,timeout=180);evidence.update(response=response,wall_seconds=time.perf_counter()-tick)
                        decision=guard(response.get('response',''),row)
                        actual=response.get('prompt_eval_count');expected=eligible[row['id']]['models'][model]['retry_prompt_tokens' if attempt else 'prompt_tokens']
                        evidence.update(guard=decision,expected_prompt_tokens=expected,token_count_matches=actual==expected)
                        if actual!=expected:
                            entry['attempts'].append(evidence);entry.update(status='tokenizer_runtime_mismatch',metrics=score(row,None))
                            path.write_text(json.dumps(entry,ensure_ascii=False,indent=2),encoding='utf-8')
                            raise TokenMismatchError('Runtime prompt token count mismatch; model campaign stopped')
                        entry['attempts'].append(evidence);entry.update(status=decision['status'],metrics=score(row,decision['span']))
                        if decision['status']!='rejected_by_guard':break
                    except TokenMismatchError:
                        raise
                    except Exception as ex:
                        evidence.update(error=f'{type(ex).__name__}: {ex}',wall_seconds=time.perf_counter()-tick)
                        entry['attempts'].append(evidence);entry.update(status='transport_error');break
                try:entry['loaded_models']=client.request('/api/ps',timeout=5)
                except Exception as ex:entry['memory_inspection_error']=str(ex)
            else:entry['non_evaluable_reason']='common_prompt_budget_exceeded_no_truncation'
            path.write_text(json.dumps(entry,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps({'model':model,'done':i+1,'total':len(rows),'partition':row['partition'],'status':entry['status'],
                               'wall_s':sum(a.get('wall_seconds',0) for a in entry['attempts'])}),flush=True)
    if args.preflight_only:return
    if any(len(list((out/'model-generations'/m).glob('*.json')))!=len(rows) for m in MODELS):
        print('Campaign incomplete: raw outputs preserved; no aggregate model conclusion.',flush=True)
        return
    baseline=json.loads((out/'baselines/results.json').read_text(encoding='utf-8'));folds=baseline['project_fold_map'];results={}
    for model in MODELS:
        records=[json.loads(p.read_text(encoding='utf-8')) for p in (out/'model-generations'/model).glob('*.json')]
        if len(records)!=len(rows):raise ValueError('Incomplete model campaign')
        import collections
        results[model]={'val':summary([r for r in records if r['original_partition']=='val']), 'cv_oof':summary(records),
                        'counts':dict(collections.Counter(r['status'] for r in records)),
                        'fold_assignment':{r['id']:folds[r['project']] for r in records},'base_zero_shot_predictions_reused':True}
        for scope,subset in [('val',[r for r in records if r['original_partition']=='val']),('all_development',records)]:
            scored=[r for r in subset if r['attempts']]
            results[model][scope+'_compliance']={'cases':len(subset),'attempted':len(scored),
               'json_ok_first':sum(r['attempts'][0].get('guard',{}).get('json_ok',False) for r in scored),
               'json_ok_final':sum(r['attempts'][-1].get('guard',{}).get('json_ok',False) for r in scored),
               'schema_ok_final':sum(r['attempts'][-1].get('guard',{}).get('schema_ok',False) for r in scored),
               'references_ok_final':sum(r['attempts'][-1].get('guard',{}).get('references_ok',False) for r in scored),
               'counts':dict(collections.Counter(r['status'] for r in subset))}
        latencies=[sum(a.get('wall_seconds',0) for a in r['attempts']) for r in records if r['attempts']]
        import numpy as np
        results[model]['latency_wall_seconds']={'n':len(latencies),'median':float(np.median(latencies)),
                                               'p90':float(np.quantile(latencies,.9)),'total':sum(latencies)}
    (out/'model-results.json').write_text(json.dumps({'results':results,'test_opened':False,'status':'exploratory_never_demonstrated'},ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':main()
