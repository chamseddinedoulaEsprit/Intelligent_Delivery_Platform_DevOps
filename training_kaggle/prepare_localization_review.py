"""Build train-only review proposals; never manufacture approved SFT labels."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from training_kaggle.audit_defects4j_evidence import audit
from training_kaggle.evaluate_frozen_localization import SYSTEM, validate


def prepare(review, reproductions, out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    rows=[json.loads(x) for x in Path(review).read_text(encoding='utf-8').splitlines() if x.strip()]
    train=[r for r in rows if r['split']=='train']
    forbidden={r['repository_id'] for r in rows if r['split']!='train'}
    assert train and not ({r['repository_id'] for r in train}&forbidden)
    selected=out/'train-execution.jsonl'
    selected.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in train),encoding='utf-8')
    report=audit(selected,reproductions,out/'evidence','candidates-enriched.json')
    packets=[json.loads(x) for x in (out/'evidence/review_packets.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
    proposals=[]
    for packet in packets:
        request=packet['input']
        candidates=request['tool_outputs']['candidates']
        targets=set(packet['reference']['patch_touched_files'])
        matched=list(dict.fromkeys(c['file'] for c in candidates if c['file'] in targets))
        ids=list(dict.fromkeys(e['id'] for e in request['evidence'] if e.get('file') in matched))
        if matched and ids:
            answer={'task':'fault_localization','status':'candidate','ranked_files':matched,
                'evidence_ids':ids,'explanation':'Candidate source files are supported by the supplied excerpts. The exact causal mechanism requires review.',
                'confidence':None,'authorizes_execution':False}
            label_basis='official_patch_file_overlap_weak_supervision'
        else:
            answer={'task':'fault_localization','status':'insufficient_evidence','ranked_files':[],
                'evidence_ids':[],'explanation':'The available candidates do not provide a verified localization. Additional production code and failure analysis are required.',
                'confidence':None,'authorizes_execution':False}
            label_basis='candidate_coverage_gap_requires_review'
        assert not validate(json.dumps(answer),request)[1]
        folder=Path(reproductions)/'artifacts'/request['incident_id']
        candidate_kind='enriched' if (folder/'candidates-enriched.json').exists() else 'stack_frames_fallback'
        proposals.append({'sample_id':packet['sample_id'],'split':'train','repository_id':packet['repository_id'],
            'family_id':packet['family_id'],'source_revision':packet['source_revision'],
            'input':request,'reference':packet['reference'],'proposed_response':answer,
            'label_basis':label_basis,'candidate_generation':candidate_kind,
            'annotation':{'status':'pending','reviewer':None,'expected_output':None},
            'training_approved':False,'review_required':['Failure signature and evidence support',
                'Candidate completeness and abstention','Project license and privacy',
                'Ranking relevance: patch order is not a judged relevance ranking'],
            'draft_messages':[{'role':'system','content':SYSTEM},
                {'role':'user','content':json.dumps(request,ensure_ascii=False)},
                {'role':'assistant','content':json.dumps(answer,ensure_ascii=False)}]})
    path=out/'annotation_queue.jsonl'
    path.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in proposals),encoding='utf-8')
    manifest={'planned_train_cases':len(train),'review_proposals':len(proposals),
        'statuses':report['statuses'],'proposed_statuses':dict(Counter(r['proposed_response']['status'] for r in proposals)),
        'candidate_generation':dict(Counter(r['candidate_generation'] for r in proposals)),
        'train_projects':sorted({r['repository_id'] for r in train}),
        'excluded_validation_test_projects':sorted(forbidden),'approved_rows':0,
        'training_executed':False,'expert_validated':False,
        'annotation_queue_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'limitations':['Patch labels are weak supervision, not causal explanations',
            'Drafts are not admitted SFT samples','Candidate generation versions can differ',
            'Proposals require review; no ranking ground truth is claimed']}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('review','reproductions','out'):parser.add_argument('--'+key,required=True)
    args=parser.parse_args()
    print(json.dumps(prepare(args.review,args.reproductions,args.out),indent=2))
