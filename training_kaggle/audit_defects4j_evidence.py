"""Export completed reproductions for review and evaluate patch-location recall.

Reads reference metadata only for evaluation. No automatic human approval,
causal labels or confidence scores are created.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


def audit(review, reproductions, out, candidate_filename='candidates.json'):
    rows = [json.loads(line) for line in Path(review).read_text().splitlines() if line.strip()]
    root, out = Path(reproductions), Path(out)
    out.mkdir(parents=True, exist_ok=False)
    packets, ranks, statuses = [], [], Counter()
    for row in rows:
        bug = row['repository_id']+'-'+row['upstream_record']['bug.id']
        folder = root/'artifacts'/bug
        if not (folder/'metadata.json').exists():
            statuses['pending_execution'] += 1
            continue
        meta = json.loads((folder/'metadata.json').read_text())
        statuses[meta['reproduction_status']] += 1
        if meta['reproduction_status'] != 'reproduced':
            continue
        evidence = []
        trace = folder/'stack_trace.txt'
        if trace.exists():
            data = trace.read_bytes()
            evidence.append({'id': 'local-trace-'+hashlib.sha256(data).hexdigest()[:16],
                'source': 'local_reproduction', 'artifact': str(trace),
                'sha256': hashlib.sha256(data).hexdigest(), 'content': data.decode(errors='replace')})
        candidate_path = folder/candidate_filename
        if not candidate_path.exists():
            candidate_path = folder/'candidates.json'
        candidates = json.loads(candidate_path.read_text())
        for candidate in candidates:
            evidence.append({'id': 'code-'+candidate['source_sha256'][:16]+'-'+str(candidate['line']),
                'source': 'buggy_source_excerpt', 'file': candidate['file'],
                'sha256': candidate['source_sha256'], 'content': candidate['code_excerpt']})
        request = {'task': 'fault_localization', 'incident_id': bug,
            'context': {'failing_tests': row['input']['context']['failing_tests']},
            'tool_outputs': {'candidates': candidates, 'confidence': None}, 'evidence': evidence}
        references = row['target_metadata']['patch_touched_files']
        rank = next((i+1 for i,c in enumerate(candidates) if c['file'] in references), None)
        ranks.append(rank)
        packets.append({'sample_id': row['sample_id'], 'split': row['split'],
            'source_dataset': 'Defects4J', 'source_revision': row['source_revision'],
            'repository_id': row['repository_id'], 'family_id': row['family_id'],
            'input': request, 'reference': {'patch_touched_files': references,
                'first_matching_candidate_rank': rank, 'root_cause_validated': False},
            'annotation': {'status': 'pending', 'reviewer': None, 'expected_output': None},
            'training_approved': False, 'requires_review': ['Trace error signature comparison',
                'Evidence support of explanation', 'Upstream project license',
                'Candidate completeness and justified abstention']})
    (out/'review_packets.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in packets), encoding='utf-8')
    # Qwen-facing exports exclude reference and annotation completely.
    for split in ('train', 'validation', 'test'):
        (out/(split+'-inputs.jsonl')).write_text(''.join(json.dumps(r['input'],ensure_ascii=False)+'\n' for r in packets if r['split']==split), encoding='utf-8')
    n=len(ranks)
    report={'total_candidates':len(rows), 'statuses':dict(statuses), 'review_packets':len(packets),
        'rows_without_code_candidates':sum(not r['input']['tool_outputs']['candidates'] for r in packets),
        'patch_location_metrics': {'rows':n,
            'top1':sum(r==1 for r in ranks)/n if n else None,
            'top3':sum(r is not None and r<=3 for r in ranks)/n if n else None,
            'mrr':sum(1/r for r in ranks if r is not None)/n if n else None},
        'approved_rows':0, 'training_executed':False, 'expert_validated':False,
        'limitations':['Metrics concern patch locations, not causal correctness',
            'Snapshot of completed executions, not a final 134-case benchmark',
            'Stack-frame-order candidate generation can miss faulty code']}
    (out/'inventory.json').write_text(json.dumps(report,indent=2), encoding='utf-8')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review',required=True)
    parser.add_argument('--reproductions',required=True)
    parser.add_argument('--out',required=True)
    parser.add_argument('--candidate-filename',default='candidates.json',choices=['candidates.json','candidates-enriched.json'])
    args=parser.parse_args()
    print(json.dumps(audit(args.review,args.reproductions,args.out,args.candidate_filename),indent=2))
