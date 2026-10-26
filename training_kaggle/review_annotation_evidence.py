"""Technical evidence review; does not impersonate a human reviewer."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def errors(trace):
    return [s for s in trace.splitlines() if re.match(r'^[\w.$]+(?:Exception|Error)(?::|$)', s)]


def review(drafts, official, reproductions, out):
    rows=[json.loads(s) for s in Path(drafts).read_text(encoding='utf-8').splitlines() if s.strip()]
    references={r['sample_id']:r for r in [json.loads(s) for s in Path(official).read_text(encoding='utf-8').splitlines() if s.strip()]}
    out=Path(out); out.mkdir(parents=True,exist_ok=False)
    notes=[]
    for row in rows:
        original=references[row['sample_id']]
        request=row['input']
        trace=next(e['content'] for e in request['evidence'] if e['source']=='local_reproduction')
        old=original['input']['evidence'][0]['content']
        local_tests=re.findall(r'^--- (.+)$',trace,re.M)
        official_tests=original['input']['context']['failing_tests']
        local_errors,official_errors=errors(trace),errors(old)
        types=lambda values:[s.split(':',1)[0] for s in values]
        bug=request['incident_id']
        work=Path(reproductions)/'artifacts'/bug/'worktree'
        source_checks=[]
        for candidate in request['tool_outputs']['candidates']:
            path=work/candidate['file']
            matches=path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==candidate['source_sha256']
            source_checks.append({'file':candidate['file'],'method':candidate['method'],'sha256_matches':matches})
        findings={'trigger_tests_match':set(local_tests)==set(official_tests),
            'exception_types_match':types(local_errors)==types(official_errors),
            'error_messages_exact_match':local_errors==official_errors,
            'source_hashes_match':all(c['sha256_matches'] for c in source_checks),
            'source_checks':source_checks}
        answer=row['annotation']['draft_response']
        notes.append({'sample_id':row['sample_id'],'draft_status':answer['status'],
            'technical_checks':findings,'review_provenance':'automated_technical_audit',
            'semantic_support':'not_human_evaluated','human_review_status':'pending',
            'training_approved':False,
            'review_notes':['Candidate means an investigation target, not a confirmed fault.',
                'An abstention draft is conservative; its correctness is not established by schema checks.',
                'Project license review and causal explanation review remain pending.']})
    (out/'technical_reviews.jsonl').write_text(''.join(json.dumps(n,ensure_ascii=False)+'\n' for n in notes),encoding='utf-8')
    summary={'rows':len(notes),'trigger_tests_match':sum(n['technical_checks']['trigger_tests_match'] for n in notes),
        'exception_types_match':sum(n['technical_checks']['exception_types_match'] for n in notes),
        'error_messages_exact_match':sum(n['technical_checks']['error_messages_exact_match'] for n in notes),
        'source_hashes_match':sum(n['technical_checks']['source_hashes_match'] for n in notes),
        'human_approved_rows':0,'training_executed':False}
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('drafts','official','reproductions','out'): parser.add_argument('--'+name,required=True)
    args=parser.parse_args()
    print(json.dumps(review(args.drafts,args.official,args.reproductions,args.out),indent=2))
