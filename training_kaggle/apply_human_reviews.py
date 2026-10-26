"""Apply explicit reviewer decisions to frozen packets, never auto-approve."""
import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path
from training_kaggle.evidence_contract import validate_response


def apply(source, decisions, out):
    source=Path(source)
    rows=[json.loads(s) for s in source.read_text(encoding='utf-8').splitlines() if s.strip()]
    submission=json.loads(Path(decisions).read_text(encoding='utf-8'))
    if submission['source_sha256'] != hashlib.sha256(source.read_bytes()).hexdigest():
        raise ValueError('Review belongs to a different frozen source')
    indexed={r['sample_id']:r for r in rows}
    seen=set()
    for decision in submission['decisions']:
        identity=decision['sample_id']
        if identity in seen or identity not in indexed:
            raise ValueError('Duplicate or unknown review')
        seen.add(identity)
        row=indexed[identity]
        status=decision['status']
        if status=='pending':
            continue
        if status not in {'approved','needs_revision','rejected'}:
            raise ValueError('Invalid review status')
        if not decision.get('reviewer','').strip() or not decision.get('justification','').strip():
            raise ValueError('Named reviewer and justification required')
        reviewed_at=datetime.fromisoformat(decision['review_date'].replace('Z','+00:00'))
        if reviewed_at.tzinfo is None:
            raise ValueError('Review date requires timezone')
        answer=decision.get('response') or row['annotation']['draft_response']
        if status=='approved':
            if decision.get('license_review')!='approved' or decision.get('privacy_review')!='approved':
                raise ValueError('License and privacy review required')
            if decision.get('support_label') not in {'SUPPORTED','PARTIALLY_SUPPORTED','INSUFFICIENT_EVIDENCE'}:
                raise ValueError('Evidence support label required')
            if validate_response(row['input'],answer)['errors']:
                raise ValueError('Invalid approved response')
        row['annotation'].update(status=status, reviewer=decision['reviewer'],
            review_date=decision['review_date'], justification=decision['justification'],
            support_label=decision.get('support_label'),
            expected_output=answer if status=='approved' else None,
            provenance='human_review_assertion')
        row['data_license_review']=decision.get('license_review')
        row['privacy_review']=decision.get('privacy_review')
        row['training_approved']=status=='approved'
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    (out/'reviewed_packets.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    approved=[r for r in rows if r['training_approved']]
    report={'rows':len(rows),'human_approved_rows':len(approved),
        'approved_by_split':{s:sum(r['split']==s for r in approved) for s in ('train','validation','test')},
        'training_executed':False,'expert_validated':False,
        'note':'Reviewer metadata is an assertion. These packets still need explicit conversion to the training schema.'}
    (out/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('source','decisions','out'):parser.add_argument('--'+key,required=True)
    args=parser.parse_args()
    print(json.dumps(apply(args.source,args.decisions,args.out),indent=2))
