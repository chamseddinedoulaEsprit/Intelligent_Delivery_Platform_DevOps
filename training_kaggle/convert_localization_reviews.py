"""Convert only explicit, source-bound review decisions to QLoRA JSONL."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from training_kaggle.evaluate_frozen_localization import validate
from training_kaggle.localization_contract import FORBIDDEN_TRAIN


def read_jsonl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]


def convert(train_packets, train_decisions, validation_packets, validation_decisions, out):
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    all_rows={};counts={}
    for split,packets,decisions in [('train',train_packets,train_decisions),
                                    ('validation',validation_packets,validation_decisions)]:
        source=Path(packets);rows=read_jsonl(source)
        form=json.loads(Path(decisions).read_text(encoding='utf-8'))
        source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
        if form.get('source_packets_sha256')!=source_sha:
            raise ValueError('Stale '+split+' decision file: source packets changed')
        indexed={r['sample_id']:r for r in rows}
        if len(indexed)!=len(rows):raise ValueError('Duplicate packets')
        answers=form.get('decisions',[])
        if len(answers)!=len(rows) or {d['sample_id'] for d in answers}!=set(indexed):
            raise ValueError('Every packet needs one current review decision')
        if len({d['sample_id'] for d in answers})!=len(answers):raise ValueError('Duplicate decisions')
        ready=[];counts[split]={'source_rows':len(rows),'approved':0,'pending':0,'needs_revision':0,'rejected':0}
        for d in answers:
            row=indexed[d['sample_id']];request=row['input']
            if row['split']!=split or (split=='train' and row['repository_id'] in FORBIDDEN_TRAIN):
                raise ValueError('Partition violation')
            if split=='validation' and row['repository_id'] not in {'Chart','JxPath','Mockito'}:
                raise ValueError('Unexpected validation project')
            if d.get('input_sha256')!=row['input_sha256']:
                raise ValueError('Stale per-case review: '+row['sample_id'])
            status=d.get('status')
            if status not in {'pending','approved','needs_revision','rejected'}:
                raise ValueError('Unknown decision status')
            counts[split][status]+=1
            if status!='approved':continue
            if any(not isinstance(d.get(key),str) or not d[key].strip()
                   for key in ('reviewer','reviewed_at','justification')):
                raise ValueError('Named, dated justification required')
            date=datetime.fromisoformat(d['reviewed_at'].replace('Z','+00:00'))
            if date.tzinfo is None or date>datetime.now(timezone.utc):
                raise ValueError('Review timestamp must be aware and not future')
            if d.get('license_review')!='approved' or d.get('privacy_review')!='approved':
                raise ValueError('Explicit license and privacy review required')
            if d.get('support_label') not in {'SUPPORTED','PARTIALLY_SUPPORTED','INSUFFICIENT_EVIDENCE'}:
                raise ValueError('Support label required')
            answer=d.get('response')
            if not isinstance(answer,dict) or validate(json.dumps(answer),request)[1]:
                raise ValueError('Reviewed response invalid or not supplied: '+row['sample_id'])
            if answer['status']=='candidate' and d['support_label']=='INSUFFICIENT_EVIDENCE':
                raise ValueError('Contradictory support label')
            if answer['status']=='insufficient_evidence' and d['support_label']!='INSUFFICIENT_EVIDENCE':
                raise ValueError('Abstention support label required')
            user=json.dumps(request,ensure_ascii=False)
            if any(key in user for key in ('patch_touched_files','target_metadata','expected_output')):
                raise ValueError('Oracle key in model input')
            from training_kaggle.evaluate_frozen_localization import SYSTEM
            ready.append({'schema_version':'localization-reviewed-v1','split':split,
                'sample_id':row['sample_id'],'family_id':row['family_id'],
                'repository_id':row['repository_id'],'source_dataset':'Defects4J',
                'source_revision':row['source_revision'],'source_queue_sha256':source_sha,
                'input_sha256':row['input_sha256'],'supervision_regime':'human_reviewed',
                'training_approved':True,'license_review':'approved','privacy_review':'approved',
                'review':{'status':'approved','reviewer':d['reviewer'],'reviewed_at':d['reviewed_at'],
                    'justification':d['justification'],'support_label':d['support_label']},
                'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':user},
                    {'role':'assistant','content':json.dumps(answer,ensure_ascii=False)}]})
        all_rows[split]=ready
    if {r['repository_id'] for r in all_rows['train']}&{r['repository_id'] for r in all_rows['validation']}:
        raise ValueError('Repository crosses partitions')
    out.mkdir(parents=True)
    for split,rows in all_rows.items():
        (out/(split+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    report={'schema':'localization-reviewed-v1','counts':counts,
        'train_rows':len(all_rows['train']),'validation_rows':len(all_rows['validation']),
        'training_executed':False,'expert_validated':False,
        'note':'Reviewer metadata records explicit assertions; technical validation cannot establish semantic truth.'}
    (out/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('train-packets','train-decisions','validation-packets','validation-decisions','out'):
        p.add_argument('--'+key,required=True)
    a=p.parse_args()
    print(json.dumps(convert(a.train_packets,a.train_decisions,a.validation_packets,a.validation_decisions,a.out),indent=2))
