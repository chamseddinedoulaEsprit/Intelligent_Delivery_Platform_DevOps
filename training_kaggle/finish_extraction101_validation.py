"""Finish validation only; one explicitly authorized Llama transport correction."""
import argparse
import json
import time
from pathlib import Path
from lab.llm import OllamaClient
from training_kaggle.extraction101_eval_common import load_dev,render,score,summary,sha
from training_kaggle.evaluate_extraction101_ollama import MODELS,payload,guard

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--artifacts',required=True);ap.add_argument('--data',default='data/1_01')
    a=ap.parse_args();p=Path(a.artifacts);out=p/'finish-validation';out.mkdir(exist_ok=False)
    rows=load_dev(a.data)[0]['val'];lengths=json.loads((p/'token-lengths-v2.json').read_text(encoding='utf-8'))
    tokenmap={r['id']:r for r in lengths['rows']};client=OllamaClient()
    tags=client.request('/api/tags',timeout=10)
    assert all(any(r['name']==tag and r['digest']==dig for r in tags['models']) for tag,dig in MODELS.values())
    errorrows=[]
    for row in rows:
        original=json.loads((p/'model-generations/llama'/(row['id']+'.json')).read_text(encoding='utf-8'))
        if original['status']=='transport_error':errorrows.append(row)
    assert len(errorrows)==8
    ctx=max(tokenmap[r['id']]['models']['llama']['retry_prompt_tokens'] for r in errorrows)+512
    plan={'decision_rule':{'case1':'F1>=TFIDF and reference validity>=.90 and accepted/20>=.70',
          'case2':'bases fail case1 for extraction/coverage AND Qwen JSON>=.80',
          'case3':'no usable model AND TFIDF better'},'llama_retry_ids':[r['id'] for r in errorrows],
          'llama_num_ctx':ctx,'llama_timeout_s':600,'llama_transport_retry':1,'keep_alive':'30m',
          'sequential':True,'test_opened':False,'adaptation_training':False,
          'ratio_policy':'all validation fractions use denominator 20; attempted-only also reported'}
    (out/'frozen-plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
    (out/'frozen-plan.sha256').write_text(sha(out/'frozen-plan.json'),encoding='utf-8')
    selected={}
    for row in rows:
        target=p/'model-generations/qwen'/(row['id']+'.json')
        if target.exists():entry=json.loads(target.read_text(encoding='utf-8'))
        else:
            entry={'id':row['id'],'project':row['project'],'original_partition':'val','model':'qwen','attempts':[],
                   'status':'non_evaluable','metrics':score(row,None),'model_digest':MODELS['qwen'][1]}
            if tokenmap[row['id']]['joint_eligible']:
                for attempt in range(2):
                    req=payload('qwen',render('qwen',row,retry=attempt==1));start=time.perf_counter()
                    trace={'attempt':attempt+1,'request':req}
                    try:
                        response=client.request('/api/generate',req,timeout=180);decision=guard(response.get('response',''),row)
                        expected=tokenmap[row['id']]['models']['qwen']['retry_prompt_tokens' if attempt else 'prompt_tokens']
                        assert response['prompt_eval_count']==expected,'Prompt token mismatch'
                        trace.update(response=response,guard=decision,wall_seconds=time.perf_counter()-start)
                        entry['attempts'].append(trace);entry.update(status=decision['status'],metrics=score(row,decision['span']))
                        if decision['status']!='rejected_by_guard':break
                    except Exception as ex:
                        trace.update(error=str(ex),wall_seconds=time.perf_counter()-start);entry['attempts'].append(trace);entry['status']='transport_error';break
                try:entry['loaded_models']=client.request('/api/ps',timeout=5)
                except Exception as ex:entry['memory_error']=str(ex)
            target.write_text(json.dumps(entry,ensure_ascii=False,indent=2),encoding='utf-8')
        selected[row['id']]=entry
        print(json.dumps({'model':'qwen','id':row['id'],'status':entry['status'],'complete':len(selected),'total':20}),flush=True)
    (out/'qwen-val-results.json').write_text(json.dumps(list(selected.values()),ensure_ascii=False,indent=2),encoding='utf-8')
    corrected={};unreliable=False
    for row in errorrows:
        entry={'id':row['id'],'project':row['project'],'original_partition':'val','model':'llama','attempts':[],
               'status':'transport_error','metrics':score(row,None),'technical_correction':plan}
        for attempt in range(2):
            req=payload('llama',render('llama',row));req['options']['num_ctx']=ctx;req['keep_alive']='30m'
            trace={'attempt':attempt+1,'request':req};start=time.perf_counter()
            try:
                response=client.request('/api/generate',req,timeout=600);decision=guard(response.get('response',''),row)
                assert response['prompt_eval_count']==tokenmap[row['id']]['models']['llama']['prompt_tokens'],'Prompt token mismatch'
                trace.update(response=response,guard=decision,wall_seconds=time.perf_counter()-start)
                entry['attempts'].append(trace);entry.update(status=decision['status'],metrics=score(row,decision['span']));break
            except Exception as ex:
                trace.update(error=str(ex),wall_seconds=time.perf_counter()-start);entry['attempts'].append(trace)
        try:entry['loaded_models']=client.request('/api/ps',timeout=5)
        except Exception as ex:entry['memory_error']=str(ex)
        (out/('llama-correction-'+row['id']+'.json')).write_text(json.dumps(entry,ensure_ascii=False,indent=2),encoding='utf-8')
        corrected[row['id']]=entry
        print(json.dumps({'model':'llama','corrected':len(corrected),'status':entry['status']}),flush=True)
        if entry['status']=='transport_error':unreliable=True;break
    final=[]
    for row in rows:
        original=json.loads((p/'model-generations/llama'/(row['id']+'.json')).read_text(encoding='utf-8'))
        final.append(corrected.get(row['id'],original))
    (out/'llama-val-results.json').write_text(json.dumps({'rows':final,'unreliable_on_target_pc':unreliable,
          'correction_cases_attempted':len(corrected),'correction_cases_not_attempted_after_stop':8-len(corrected)},ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'complete.json').write_text(json.dumps({'val_completed':True,'test_opened':False,'llama_unreliable':unreliable}),encoding='utf-8')

if __name__=='__main__':main()
