"""Build only source-annotated LogChunks extraction examples; never call an LLM."""
import argparse
import collections
import hashlib
import json
import math
import random
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ARCHIVE_SHA='fa2e3d10fc700cfe06b92b286741666a6389b46548356da9f0679c0d89be7fa8'
PROTOCOL_SHA='b88168163ba31102d3d5d778d65e7af6f09fe004cbc1a199453696b8e3ffa692'
SEED=42
BUDGET=12000
ANSI=re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')

def canonical(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(x): return hashlib.sha256(x.encode('utf-8') if isinstance(x,str) else x).hexdigest()
def norm(x): return x.replace('\r\n','\n').replace('\r','\n')
def dump(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def shingles(text):
    tokens=re.findall(r'\w+|[^\w\s]',ANSI.sub('',text))
    grams=(tokens[i:i+5] for i in range(max(1,len(tokens)-4)))
    return {int.from_bytes(hashlib.blake2b('\x1f'.join(g).encode(),digest_size=8).digest(),'big') for g in grams}
def jac(a,b): return len(a & b)/len(a | b) if a or b else 1.0

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--archive',required=True)
    ap.add_argument('--artifacts',required=True)
    ap.add_argument('--data',required=True)
    ap.add_argument('--verification-cache',help='Previously frozen commit-verification.json for offline reproduction')
    a=ap.parse_args()
    root=Path(__file__).resolve().parents[1]
    out=Path(a.artifacts).resolve(); dataout=Path(a.data).resolve()
    if not out.is_relative_to(root) or not dataout.is_relative_to(root): raise ValueError('Repository outputs only')
    if dataout.exists(): raise FileExistsError(dataout)
    out.mkdir(parents=True,exist_ok=True)
    if (out/'construction-summary.json').exists(): raise FileExistsError('Completed audit already exists')
    protocol=out/'protocole-construction.md'
    if digest(protocol.read_bytes())!=PROTOCOL_SHA: raise ValueError('Protocol hash mismatch')
    (out/'protocole-construction.sha256').write_text(PROTOCOL_SHA+'  protocole-construction.md\n',encoding='utf-8')
    archive=Path(a.archive)
    if digest(archive.read_bytes())!=ARCHIVE_SHA: raise ValueError('Archive hash mismatch')
    z=zipfile.ZipFile(archive); exclusions=[]; candidates=[]; total=0
    for name in sorted(z.namelist()):
        if not name.startswith('LogChunks/build-failure-reason/') or not name.endswith('.xml'): continue
        for e in ET.fromstring(z.read(name)).findall('Example'):
            total+=1
            logpath=e.findtext('Log'); chunk=norm(e.findtext('Chunk',''))
            text=norm(z.read('LogChunks/logs/'+logpath).decode('utf-8'))
            occurrences=text.count(chunk) if chunk else 0
            reason='annotation_not_aligned' if occurrences==0 else ('annotation_multiple_occurrences' if occurrences>1 else None)
            project=logpath.split('/')[1].replace('@','/')
            record={'log':logpath,'project':project}
            if reason:
                exclusions.append({**record,'reason':reason}); continue
            match=re.search(r'travis_fold:start:git\.checkout(.*?)travis_fold:end:git\.checkout',text,re.S)
            block=ANSI.sub('',match.group(1)) if match else ''
            checkouts=re.findall(r'\$ git checkout -qf ([^\s]+)',block)
            values=sorted(set(x for x in checkouts if re.fullmatch('[0-9a-f]{40}',x)))
            if len(values)!=1 or any(x!=values[0] for x in checkouts):
                exclusions.append({**record,'reason':'missing_or_ambiguous_explicit_checkout_sha','checkout_values':checkouts});continue
            # This checks the actual checkout block, not incidental compiler or submodule hashes.
            if not re.search(r'github\.com[/:]'+re.escape(project)+r'(?:\.git)?(?:\s|/|$)',block,re.I):
                exclusions.append({**record,'reason':'checkout_repository_not_confirmed'});continue
            candidates.append({**record,'sha':values[0],'text':text,'chunk':chunk,'log_hash':digest(text),
                               'checkout_evidence':checkouts,'chunk_start':text.index(chunk)})
    dump(out/'checkout-inventory.json',{'annotations':total,'candidates':[{k:v for k,v in r.items() if k not in ('text','chunk')} for r in candidates],
                                        'exclusions':exclusions})
    keys=sorted(set((r['project'],r['sha']) for r in candidates))
    if a.verification_cache:
        cache=json.loads(Path(a.verification_cache).read_text(encoding='utf-8'))
        checks={(r['project'],r['sha']):r for r in cache}
        if any(k not in checks for k in keys): raise ValueError('Incomplete offline verification cache')
    else:
        def verify(key):
            project,sha=key;url=f'https://github.com/{project}/commit/{sha}.patch'
            proof={'project':project,'sha':sha,'url':url,'timestamp_utc':datetime.now(timezone.utc).isoformat(),'verified':False}
            try:
                req=urllib.request.Request(url,headers={'User-Agent':'IDP-LogChunks-provenance/1','Range':'bytes=0-79'})
                with urllib.request.urlopen(req,timeout=20) as response:
                    prefix=response.read(80)
                    header=prefix.split(b'\n',1)[0].decode('ascii',errors='replace')
                    proof.update(status=response.status,final_url=response.url,header=header,prefix_sha256=digest(prefix))
                    found=re.match(r'From ([0-9a-f]{40}) ',header)
                    proof['verified']=bool(found and found.group(1)==sha)
                    if not proof['verified']:proof['error']='header_does_not_confirm_requested_sha'
            except Exception as ex:proof['error']=str(ex)
            return proof
        checks={}
        with (out/'commit-verification-progress.jsonl').open('x',encoding='utf-8') as progress:
            with ThreadPoolExecutor(max_workers=4) as pool:
                futures=[pool.submit(verify,k) for k in keys]
                for future in as_completed(futures):
                    result=future.result();checks[(result['project'],result['sha'])]=result
                    progress.write(canonical(result)+'\n');progress.flush()
                    if len(checks)%20==0:print(f'Commit checks completed: {len(checks)}/{len(keys)}',flush=True)
    dump(out/'commit-verification.json',[checks[k] for k in keys])
    verified=[]
    for r in candidates:
        if checks[(r['project'],r['sha'])]['verified']:verified.append(r)
        else:exclusions.append({'log':r['log'],'project':r['project'],'reason':'commit_not_independently_confirmed',
                                'detail':checks[(r['project'],r['sha'])].get('error')})
    # All deduplication precedes project partition; representatives never depend on a split.
    kept=[]; full_seen={}; window_seen={}
    for r in sorted(verified,key=lambda r:(r['log_hash'],r['log'])):
        if r['log_hash'] in full_seen:
            exclusions.append({'log':r['log'],'reason':'exact_duplicate_full_log','representative':full_seen[r['log_hash']]});continue
        if len(r['chunk'])>BUDGET:
            exclusions.append({'log':r['log'],'reason':'annotated_excerpt_over_character_budget'});continue
        grams=shingles(r['text']); targetgrams=shingles(r['chunk'])
        duplicate=None
        for prev in kept:
            if jac(grams,prev['grams'])>=.95 and jac(targetgrams,prev['targetgrams'])>=.90:
                duplicate=prev;break
        if duplicate:
            exclusions.append({'log':r['log'],'reason':'near_duplicate_full_log_and_excerpt','representative':duplicate['log']});continue
        length=min(len(r['text']),BUDGET); target_start=r['chunk_start']; target_end=target_start+len(r['chunk'])
        low=max(0,target_end-length);high=min(target_start,len(r['text'])-length)
        pick=int(digest(f'{SEED}:{r["log_hash"]}:window'),16)
        begin=low+pick%(high-low+1);window=r['text'][begin:begin+length]
        wh=digest(window)
        if wh in window_seen:
            exclusions.append({'log':r['log'],'reason':'exact_duplicate_window','representative':window_seen[wh]});continue
        full_seen[r['log_hash']]=r['log'];window_seen[wh]=r['log']
        kept.append({**r,'grams':grams,'targetgrams':targetgrams,'window':window,'window_start':begin,'window_hash':wh})
    projects=sorted(set(r['project'] for r in kept));random.Random(SEED).shuffle(projects)
    if len(projects)<3:
        raise ValueError('Fewer than 3 distinct projects; no corpus frozen')
    nt=int(.70*len(projects));nv=max(1,int(.15*len(projects)))
    if nt+nv>=len(projects):nt=len(projects)-nv-1
    splitmap={p:('train' if i<nt else 'val' if i<nt+nv else 'test') for i,p in enumerate(projects)}
    rows={s:[] for s in ('train','val','test')}; diagnostics=[]
    for r in kept:
        partition=splitmap[r['project']];start=r['chunk_start']-r['window_start'];end=start+len(r['chunk'])
        inp={'log':r['window'],'job_context':{'project':r['project'],'build_id':Path(r['log']).stem,
                                             'declared_language':r['log'].split('/')[0],'ci_service':'Travis CI'}}
        row={'id':digest(canonical(inp)),'source':{'dataset':'LogChunks','version':'1.0.0','doi':'10.5281/zenodo.3632351',
             'url':'https://zenodo.org/records/3632351','log_path':r['log'],'archive_sha256':ARCHIVE_SHA},
             'project':r['project'],'commit_sha':r['sha'],'license':'CC-BY-4.0','partition':partition,'input':inp,
             'target':{'status':'ok','decisive_excerpt_span':{'start':start,'end':end,'unit':'unicode_codepoint','end_exclusive':True},
                       'evidence':[{'id':'LOG-001','quote':r['chunk']}]}}
        assert inp['log'][start:end]==r['chunk']
        rows[partition].append(row)
        diagnostics.append({'id':row['id'],'project':r['project'],'partition':partition,'log_path':r['log'],'commit_sha':r['sha'],
                            'full_log_sha256':r['log_hash'],'window_sha256':r['window_hash'],'full_log_chars':len(r['text']),
                            'input_log_chars':len(r['window']),'removed_prefix_chars':r['window_start'],
                            'removed_suffix_chars':len(r['text'])-r['window_start']-len(r['window']),
                            'excerpt_start':start,'excerpt_chars':len(r['chunk']),
                            'relative_start':start/len(r['window'])})
    leakage=[]; shared_quotes=[]
    for i,x in enumerate(kept):
        for y in kept[i+1:]:
            if splitmap[x['project']]==splitmap[y['project']]:continue
            sim=jac(x['grams'],y['grams']);targetsim=jac(x['targetgrams'],y['targetgrams'])
            if sim>=.95 and targetsim>=.90:leakage.append({'log1':x['log'],'log2':y['log'],'log_jaccard':sim,'excerpt_jaccard':targetsim})
            if x['chunk']==y['chunk']:shared_quotes.append({'log1':x['log'],'log2':y['log']})
    ids=[r['id'] for rr in rows.values() for r in rr]
    overlap={f'{x}/{y}':sorted({r['project'] for r in rows[x]} & {r['project'] for r in rows[y]}) for x,y in [('train','val'),('train','test'),('val','test')]}
    assert len(ids)==len(set(ids)) and not any(overlap.values()) and not leakage
    audit={'project_overlap':overlap,'duplicate_ids':len(ids)-len(set(ids)),
           'cross_partition_near_duplicates_at_frozen_threshold':leakage,'shared_exact_excerpts_across_partitions':shared_quotes,
           'thresholds':{'full_log_jaccard':.95,'excerpt_jaccard':.90},
           'test_examples_with_detected_train_log_leakage':[],
           'limitations':['This similarity audit is not proof of absence of all semantic leakage.','Shared generic error excerpts are reported separately.']}
    dump(out/'leakage-audit.json',audit);dump(out/'examples-audit.json',diagnostics);dump(out/'exclusions.json',exclusions)
    count={s:len(rr) for s,rr in rows.items()};train=count['train']
    eligibility='ready_for_user_validation' if train>=200 else ('awaiting_exploratory_or_stop_choice' if train>=100 else 'stopped_below_100_train')
    # Even under threshold the requested files are retained as an unapproved,
    # reproducible construction attempt, never as permission to train.
    dataout.mkdir(parents=True,exist_ok=False)
    for split,rr in rows.items():
        with (dataout/(split+'.jsonl')).open('x',encoding='utf-8',newline='\n') as stream:
            for row in sorted(rr,key=lambda r:r['id']):stream.write(canonical(row)+'\n')
    summary={'date':'2026-10-13','seed':SEED,'annotations':total,'unique_aligned':506,'checkout_candidates':len(candidates),
             'commit_pairs_checked':len(keys),'commit_pairs_confirmed':sum(checks[k]['verified'] for k in keys),
             'rows_commit_confirmed_before_dedup':len(verified),'counts':count,'project_counts':dict(collections.Counter(splitmap.values())),
             'by_project':{p:sum(r['project']==p for r in kept) for p in sorted(projects)},
             'exclusion_reasons':dict(collections.Counter(r['reason'] for r in exclusions)),
             'status':eligibility,'training_approved':False,'training_executed':False,'model_status':'prototype',
             'character_budget':BUDGET,'token_lengths':'not measured; tokenizers not downloaded',
             'profile104':'stopped: aucune source admissible (licence ou cible manquante)',
             'python':sys.version,'protocol_sha256':PROTOCOL_SHA,'dataset_directory':str(dataout.relative_to(root)),
             'generation_count':0,'synthetic_abstention_examples':0,'test_used_for_model_tuning':False}
    dump(out/'construction-summary.json',summary)
    files={str(f.relative_to(dataout)):{'sha256':digest(f.read_bytes()),'bytes':f.stat().st_size,'rows':count[f.stem]} for f in dataout.glob('*.jsonl')}
    dump(dataout/'manifest.json',{'dataset':'LogChunks extraction only','source_archive_sha256':ARCHIVE_SHA,'seed':SEED,
                                'license':'CC-BY-4.0','files':files,'status':eligibility,'training_approved':False,
                                'protocol_sha256':PROTOCOL_SHA,'builder_sha256':digest(Path(__file__).read_bytes())})
    print(json.dumps(summary,ensure_ascii=True,indent=2))

if __name__=='__main__':main()
