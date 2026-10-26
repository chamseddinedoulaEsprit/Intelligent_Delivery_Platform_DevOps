"""Input-only evidence selection; original artifacts and labels stay immutable."""
import argparse,copy,hashlib,json,re
from pathlib import Path
from training_kaggle.evaluate_frozen_localization import SYSTEM,validate


def is_trace_signature(line):
    """Keep Java/JUnit exception, error and ComparisonFailure headlines."""
    return bool(re.match(r'^[\w.$]+(?:Exception|Error|Failure)(?::|$)', line))


def curate(queue,out,tokenizer_path):
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(tokenizer_path,local_files_only=True)
    rows=[json.loads(x) for x in Path(queue).read_text(encoding='utf-8').splitlines()]
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    def length(messages):
        enc=tok.apply_chat_template(messages,tokenize=True,add_generation_prompt=False,return_tensors='pt')
        return int(enc.shape[1] if hasattr(enc,'shape') else enc['input_ids'].shape[1])
    results=[]
    for original in rows:
        row=copy.deepcopy(original);request=row['input'];selection=[]
        before=length(row['draft_messages'])
        # Selection uses only supplied candidate rank and evidence content.
        # No patch reference or proposed target is inspected until selection ends.
        candidates=request['tool_outputs']['candidates'][:3]
        trace=next(e for e in request['evidence'] if e['source']=='local_reproduction')
        lines=trace['content'].splitlines()
        keep=[];blocks=0;frames=0
        for i,line in enumerate(lines):
            if line.startswith('--- '):blocks+=1;frames=0
            if blocks>2:continue
            if line.startswith('--- ') or is_trace_signature(line) or ('\tat ' in line and frames<6):
                keep.append(i)
                if '\tat ' in line:frames+=1
        limited=copy.deepcopy(trace);limited['content']='\n'.join(lines[i] for i in keep)
        limited['excerpt_sha256']=hashlib.sha256(limited['content'].encode()).hexdigest()
        selection.append({'evidence_id':trace['id'],'retained_line_numbers':[i+1 for i in keep],
            'original_line_count':len(lines),'original_sha256':trace['sha256']})
        evidence=[limited]
        selected_candidates=[]
        for c in candidates:
            c=copy.deepcopy(c)
            e=next((e for e in request['evidence'] if e.get('file')==c['file'] and e.get('content')==c['code_excerpt']),None)
            if e is None:continue
            code=c.pop('code_excerpt').splitlines()
            start=0 if c.get('heuristic')=='lexical_call_before_failing_assertion' else max(0,len(code)//2-5)
            stop=min(len(code),start+12)
            chosen=copy.deepcopy(e);chosen['content']='\n'.join(code[start:stop])
            chosen['excerpt_sha256']=hashlib.sha256(chosen['content'].encode()).hexdigest()
            c['evidence_id']=e['id'];selected_candidates.append(c)
            if not any(x['id']==e['id'] for x in evidence):evidence.append(chosen)
            selection.append({'evidence_id':e['id'],'retained_excerpt_lines':[start+1,stop],
                'original_excerpt_lines':len(code),'original_source_sha256':e['sha256']})
        request['tool_outputs']['candidates']=selected_candidates
        request['evidence']=evidence
        tests=request['context']['failing_tests'];request['context']['failing_tests']=tests[:2]
        def messages(answer):return [{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(request,ensure_ascii=False)},
            {'role':'assistant','content':json.dumps(answer,ensure_ascii=False)}]
        # Reserve completion space without using the target to choose evidence.
        reserve={'task':'fault_localization','status':'candidate','ranked_files':[c['file'] for c in selected_candidates],
            'evidence_ids':[e['id'] for e in evidence],'explanation':'Review required. '*20,'confidence':None,'authorizes_execution':False}
        while length(messages(reserve))>2048 and selected_candidates:
            selected_candidates.pop()
            allowed={c['evidence_id'] for c in selected_candidates}|{trace['id']}
            request['evidence']=[e for e in request['evidence'] if e['id'] in allowed]
            reserve['ranked_files']=[c['file'] for c in selected_candidates]
            reserve['evidence_ids']=[e['id'] for e in request['evidence']]
        answer=row['proposed_response']
        errors=[] if answer is None else validate(json.dumps(answer),request)[1]
        row['previous_proposed_response']=row.pop('proposed_response')
        row['proposed_response']=None
        row['draft_messages']=messages(answer) if answer is not None and not errors else messages(reserve)[:2]
        row['annotation']={'status':'pending','reviewer':None,'expected_output':None}
        row['training_approved']=False
        row['context_selection']={'policy':'input-ranked-first3-trace-first2-tests-v2-keep-failure-signature','original_tokens':before,
            'selected_tokens_with_completion_reserve':length(messages(reserve)),'selection':selection,
            'retained_candidate_files':[c['file'] for c in selected_candidates],
            'dropped_candidate_count':len(original['input']['tool_outputs']['candidates'])-len(selected_candidates),
            'omitted_test_count':len(tests)-min(2,len(tests)),
            'prior_response_schema_errors_after_selection':errors,
            'requires_new_semantic_review':True}
        results.append(row)
    (out/'review_queue.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in results),encoding='utf-8')
    summary={'rows':len(results),'within_2048_with_reserve':sum(r['context_selection']['selected_tokens_with_completion_reserve']<=2048 for r in results),
        'prior_response_no_longer_schema_compatible':sum(bool(r['context_selection']['prior_response_schema_errors_after_selection']) for r in results),
        'approved_rows':0,'training_executed':False,'source_queue_sha256':hashlib.sha256(Path(queue).read_bytes()).hexdigest()}
    (out/'manifest.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    return summary


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('queue','out','tokenizer'):p.add_argument('--'+k,required=True)
    a=p.parse_args();print(json.dumps(curate(a.queue,a.out,a.tokenizer),indent=2))
