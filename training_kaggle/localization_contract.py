"""Admission for reviewed localization conversations, separate from legacy SFT."""
import hashlib
import json
from datetime import datetime
from pathlib import Path
from training_kaggle.evaluate_frozen_localization import validate

FORBIDDEN_TRAIN={'Chart','Mockito','JxPath','Compress','Jsoup','Time'}


def inspect(directory):
    parts={};seen_ids=set();seen_prompts=set();seen_families=set();seen_repos=set()
    for split in ('train','validation'):
        path=Path(directory)/(split+'.jsonl')
        rows=[json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]
        if not rows:raise ValueError('No admitted localization rows: '+split)
        families=set();repos=set()
        for row in rows:
            if row.get('schema_version')!='localization-reviewed-v1' or row.get('split')!=split:
                raise ValueError('Explicit localization schema and partition required')
            if row.get('source_dataset')!='Defects4J' or not row.get('source_revision'):
                raise ValueError('Defects4J provenance required')
            if row.get('supervision_regime')!='human_reviewed' or row.get('training_approved') is not True:
                raise ValueError('Pending and weak-supervision drafts are not admitted')
            review=row.get('review',{})
            if review.get('status')!='approved' or not review.get('reviewer') or not review.get('justification'):
                raise ValueError('Explicit named review assertion required')
            date=datetime.fromisoformat(review.get('reviewed_at','').replace('Z','+00:00'))
            if date.tzinfo is None:raise ValueError('Timezone required for review')
            if row.get('license_review')!='approved' or row.get('privacy_review')!='approved':
                raise ValueError('License and privacy admission required')
            for key in ('sample_id','family_id','repository_id','source_queue_sha256'):
                if not row.get(key):raise ValueError('Missing '+key)
            if row['sample_id'] in seen_ids:raise ValueError('Duplicate sample')
            seen_ids.add(row['sample_id'])
            if row['family_id'] in seen_families:raise ValueError('Family crosses partitions')
            if row['repository_id'] in seen_repos:raise ValueError('Repository crosses partitions')
            if split=='train' and row['repository_id'] in FORBIDDEN_TRAIN:
                raise ValueError('Held-out repository in training')
            families.add(row['family_id']);repos.add(row['repository_id'])
            messages=row.get('messages',[])
            if [m['role'] for m in messages]!=['system','user','assistant']:
                raise ValueError('Exactly one conversation turn required')
            request=json.loads(messages[1]['content']);answer=json.loads(messages[2]['content'])
            def check_keys(value):
                if isinstance(value,dict):
                    if {'reference','patch_touched_files','expected_output','target_metadata'}&set(value):
                        raise ValueError('Oracle metadata in model input')
                    for v in value.values():check_keys(v)
                elif isinstance(value,list):
                    for v in value:check_keys(v)
            check_keys(request)
            errors=validate(json.dumps(answer),request)[1]
            if errors:raise ValueError('Invalid target: '+str(errors))
            digest=hashlib.sha256(json.dumps(request,sort_keys=True).encode()).hexdigest()
            if digest in seen_prompts:raise ValueError('Duplicate model input')
            seen_prompts.add(digest)
        seen_families.update(families);seen_repos.update(repos);parts[split]=rows
    return parts
