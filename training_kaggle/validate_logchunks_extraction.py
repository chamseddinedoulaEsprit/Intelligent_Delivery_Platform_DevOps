"""Validate frozen extraction records and audit actual input-window similarity."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
from training_kaggle.build_logchunks_extraction import canonical, digest, shingles, jac

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--data',required=True)
    ap.add_argument('--artifacts',required=True)
    ap.add_argument('--output',default='validation-corpus.json')
    a=ap.parse_args();p=Path(a.data);out=Path(a.artifacts)/a.output
    if out.exists():raise FileExistsError(out)
    manifest=json.loads((p/'manifest.json').read_text(encoding='utf-8'))
    checks=json.loads((Path(a.artifacts)/'commit-verification.json').read_text(encoding='utf-8'))
    confirmed={(r['project'],r['sha']) for r in checks if r['verified']}
    rows=[];project_splits={};errors=[]
    for split in ('train','val','test'):
        f=p/(split+'.jsonl')
        if digest(f.read_bytes())!=manifest['files'][f.name]['sha256']:errors.append(f'hash:{f.name}')
        for line in f.read_text(encoding='utf-8').splitlines():
            row=json.loads(line);rows.append(row)
            assert row['partition']==split
            assert row['id']==digest(canonical(row['input']))
            assert (row['project'],row['commit_sha']) in confirmed
            assert row['license']=='CC-BY-4.0'
            assert 'failure_family' not in row['target'] and row['target']['status']=='ok'
            text=row['input']['log'];span=row['target']['decisive_excerpt_span'];e=row['target']['evidence'][0]
            assert 0<=span['start']<span['end']<=len(text)<=12000
            assert text[span['start']:span['end']]==e['quote'] and text.count(e['quote'])==1
            assert e['id']=='LOG-001' # Contract: LOG-001 names input.log, not an external evidence source.
            project_splits.setdefault(row['project'],set()).add(split)
    assert all(len(s)==1 for s in project_splits.values())
    assert len({r['id'] for r in rows})==len(rows)
    assert len({digest(r['input']['log']) for r in rows})==len(rows)
    grams=[shingles(r['input']['log']) for r in rows]
    targetgrams=[shingles(r['target']['evidence'][0]['quote']) for r in rows]
    near=[]; shared=[]
    for i,x in enumerate(rows):
        for j in range(i+1,len(rows)):
            y=rows[j]
            if x['partition']==y['partition']:continue
            qx=x['target']['evidence'][0]['quote'];qy=y['target']['evidence'][0]['quote']
            if qx==qy:shared.append({'id1':x['id'],'partition1':x['partition'],'id2':y['id'],'partition2':y['partition']})
            sim=jac(grams[i],grams[j]);tsim=jac(targetgrams[i],targetgrams[j])
            if sim>=.95 and tsim>=.90:
                near.append({'id1':x['id'],'partition1':x['partition'],'id2':y['id'],'partition2':y['partition'],
                             'window_jaccard':sim,'excerpt_jaccard':tsim})
    distribution=collections.Counter(min(9,int(10*r['target']['decisive_excerpt_span']['start']/len(r['input']['log']))) for r in rows)
    result={'rows_verified':len(rows),'counts':dict(collections.Counter(r['partition'] for r in rows)),
            'schema_semantics_span_quote_sha_checks_passed':not errors,'errors':errors,
            'duplicate_ids':0,'duplicate_windows':0,'project_overlap':0,
            'cross_partition_near_duplicate_windows':near,'shared_exact_excerpts':shared,
            'relative_start_deciles':dict(sorted(distribution.items())),
            'id_contract':'SHA256 of canonical input; LOG-001 refers to input.log',
            'test_content_seen_only_by_integrity_audit':True,'models_executed':0,'training_approved':False}
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('shared_exact_excerpts','cross_partition_near_duplicate_windows')},indent=2))
    print('cross_partition_near_duplicate_windows:',len(near))
    if errors or near:raise SystemExit(1)

if __name__=='__main__': main()
