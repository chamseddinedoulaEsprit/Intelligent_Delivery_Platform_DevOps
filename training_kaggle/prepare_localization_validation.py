"""Prepare separate validation drafts from frozen validation evidence."""
import argparse
import hashlib
import json
from pathlib import Path
from training_kaggle.evaluate_frozen_localization import SYSTEM


def prepare(packets, out):
    out = Path(out)
    out.mkdir(parents=True,exist_ok=False)
    source=Path(packets)
    rows=[json.loads(x) for x in source.read_text(encoding='utf-8').splitlines() if x.strip()]
    assert rows and all(r['split']=='validation' and r['repository_id'] in {'Chart','JxPath','Mockito'} for r in rows)
    prepared=[]
    for r in rows:
        prepared.append({'sample_id':r['sample_id'],'split':'validation',
            'repository_id':r['repository_id'],'family_id':r['family_id'],
            'source_revision':r['source_revision'],'input':r['input'],
            'reference':r['reference'],'proposed_response':None,
            'draft_messages':[{'role':'system','content':SYSTEM},
                {'role':'user','content':json.dumps(r['input'],ensure_ascii=False)},
                {'role':'assistant','content':'null'}],
            'annotation':{'status':'pending','reviewer':None,'expected_output':None},
            'training_approved':False,'source_regime':'benchmark_patch_reference'})
    target=out/'review_queue.jsonl'
    target.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in prepared),encoding='utf-8')
    report={'rows':len(prepared),'projects':sorted({r['repository_id'] for r in prepared}),
        'approved_rows':0,'training_executed':False,
        'source_packets_sha256':hashlib.sha256(source.read_bytes()).hexdigest()}
    (out/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--packets',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();print(json.dumps(prepare(a.packets,a.out),indent=2))
