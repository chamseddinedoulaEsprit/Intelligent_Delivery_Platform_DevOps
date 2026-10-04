"""Local operator commands; never exposed as LLM tools."""
import argparse
import hashlib
import json
import shutil
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .store import Store,utc,clean
from .models import Registry
from .tools import execute,example
from .laboratory import command,COMPOSE,ROOT
from .scanners import compose_scan,checkov_report,trivy_report

def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(clean(value),indent=2,ensure_ascii=False),encoding='utf-8')

def environment(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    import sys,importlib.metadata
    from lab.llm import OllamaClient
    packages=sorted((d.metadata['Name']+'=='+d.version for d in importlib.metadata.distributions()),key=str.lower)
    (out/'requirements.lock.txt').write_text('\n'.join(packages)+'\n')
    images=command(['docker','image','inspect','idp-voting-vote:healthy','idp-voting-worker:healthy','idp-voting-result:healthy','redis:7.2-alpine','postgres:15-alpine'])
    raw=json.loads(images['stdout']) if images['returncode']==0 else []
    result={'at':utc(),'python':sys.version,'executable':sys.executable,'platform':sys.platform,
      'compose':command(['docker','compose','version']),'models':OllamaClient().request('/api/tags',timeout=5),
      'images':[{'id':i['Id'],'tags':i['RepoTags'],'digests':i.get('RepoDigests',[])} for i in raw],
      'deployment_target':'Loopback WSL Python service; Docker Voting App and isolated probes',
      'resources':{'memory':command(['free','-b']),'gpu':command(['nvidia-smi'])}}
    save(out/'environment.json',result)
    # Local immutable image IDs prevent unintended tag drift. No build/pull in this override.
    services={name:{'image':next(i['Id'] for i in raw if tag in i['RepoTags'])} for name,tag in
      [('vote','idp-voting-vote:healthy'),('worker','idp-voting-worker:healthy'),('result','idp-voting-result:healthy'),('redis','redis:7.2-alpine'),('db','postgres:15-alpine')] if any(tag in i['RepoTags'] for i in raw)}
    save(out/'compose.images.lock.json',{'services':services});return {'images_pinned':len(services),'packages':len(packages)}

def restore_database(source,destination):
    source=Path(source);destination=Path(destination)
    if not source.is_file():raise FileNotFoundError(source)
    if destination.exists():raise FileExistsError('Restore into a new database path; preserve existing deployment')
    Store(source).integrity();destination.parent.mkdir(parents=True,exist_ok=True)
    # SQLite backup API also handles a source with WAL safely.
    Store(source).backup(destination)
    result={'restored_at':utc(),'source':str(source),'destination':str(destination),'integrity':Store(destination).integrity(),
            'counts_equal':Store(source).counts()==Store(destination).counts()}
    return result

def import_scanner(path,kind,artifact=None,database_as_of=None):
    raw=Path(path).read_bytes();value=json.loads(raw)
    if kind=='compose':derived=compose_scan(value)
    elif kind=='checkov':derived=checkov_report(value)
    elif kind=='trivy':
        if not artifact or not database_as_of:raise ValueError('Trivy import requires artifact and database-as-of')
        derived=trivy_report(value,artifact=artifact,available_at=utc(),database_as_of=database_as_of)
    else:raise ValueError('Unknown scanner format')
    return {'derived':derived,'provenance':{'format':kind,'source_sha256':hashlib.sha256(raw).hexdigest(),
      'available_at':utc(),'source_truth_verified':False,'original_file':str(path)}}

def integrate(collection,trial,out):
    """Bind collected observations to specialized tools; never fabricate a commit diff."""
    collection=Path(collection);out=Path(out)
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True);store=Store(out/'integration.sqlite');rows={}
    restart=json.loads(Path(trial).read_text());identity=restart['id']
    store.event(identity,'isolated_restart_restoration',restart,{}, {'source':str(trial),'scope':'executed_lab'})
    p=example('2.07');p.update(decision_at=utc(),runtime_trial_id=identity)
    rows['2.07']={'input':p,'result':execute('2.07',p,store=store),'scope':'Fictional JSON simulation with independently executed Redis trial attached'}
    covrecord=json.loads((collection/'handler_tests_and_coverage.json').read_text())
    coverage=json.loads(covrecord['stdout']);commit=json.loads((collection/'git_commit.json').read_text())['stdout'].strip()
    source=ROOT/'lab/worktree/vote/app.py'
    identity_matches=source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest()==coverage['source_sha256']
    # No actual diff was collected: missing changed_lines must remain needs_data.
    p={'decision_at':utc(),'commit_id':commit,'coverage_commit_id':commit,'covered_lines':{'vote/app.py':coverage['covered_lines']},
       'provenance':'executed_handler_coverage_without_collected_commit_diff'}
    rows['3.06']={'input':p,'result':execute('3.06',p),'source_hash_matches_worktree':identity_matches,
       'executable_lines':coverage['executable_lines'],'missing':'Actual changed executable lines and clean commit-to-image attestation',
       'scope':coverage['scope']}
    configrecord=json.loads((collection/'configuration.json').read_text());config=json.loads(configrecord['stdout'])
    scan=compose_scan(config);store.event('compose-scan','scanner',config,scan,{'scope':'executed_compose_json_scanner','source_truth_verified':False})
    rows['3.05']={'scanner':scan,'scope':'Actual normalized Compose JSON; separate scoped scanner from normalized cloud-resource rules'}
    rows['3.03']={'scanner':json.loads((collection/'vulnerability_scan.json').read_text()),'scope':'Unavailable executable; no vulnerability gate validation'}
    save(out/'results.json',rows);return {'ideas':list(rows),'storage':store.integrity()}

def load_probe(base,authfile,out,explanation=False):
    accounts=json.loads(Path(authfile).read_text())['accounts'];token=next(a['token'] for a in accounts if a['role']=='operator')
    def req(path,body=None):
        start=time.monotonic();r=urllib.request.Request(base+path,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},
            data=None if body is None else json.dumps(body).encode())
        with urllib.request.urlopen(r,timeout=15) as response:return {'status':response.status,'seconds':time.monotonic()-start,'body':json.load(response)}
    with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(lambda _:req('/health/live'),range(24)))
    payload={'id':'2.03','data':example('2.03'),'mode':'llm'} if explanation else {'suite':True,'mode':'tools'}
    job=req('/api/agent-run',payload)['body']['job_id']
    for _ in range(45):
        result=req('/api/jobs/'+job)['body']
        if result['state'] in ('completed','failed','cancelled'):break
        time.sleep(3 if explanation else 1)
    result={'executed_at':utc(),'requests':24,'concurrency':4,'statuses':[r['status'] for r in rows],
       'latency_seconds':{'min':min(r['seconds'] for r in rows),'max':max(r['seconds'] for r in rows),'mean':sum(r['seconds'] for r in rows)/len(rows)},
       'suite':result,'readiness':req('/health/ready')['body'],'metrics':req('/api/metrics')['body'],
       'scope':'Small local smoke load, not capacity or SLA benchmark'}
    save(out,result);return {'requests':24,'suite_state':result['suite']['state'],'completed':result['suite'].get('result',{}).get('completed')}

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['environment','backup','restore','integrate','load','explain','train','import-scan'])
    p.add_argument('--out',required=True);p.add_argument('--source');p.add_argument('--trial');p.add_argument('--data');p.add_argument('--idea');p.add_argument('--input')
    p.add_argument('--allow-fixture',action='store_true');p.add_argument('--format',choices=['compose','trivy','checkov']);p.add_argument('--artifact');p.add_argument('--database-as-of')
    p.add_argument('--url',default='http://127.0.0.1:8003');p.add_argument('--auth-file')
    a=p.parse_args()
    if a.action=='environment':r=environment(a.out)
    elif a.action=='backup':r=Store(a.source).backup(a.out)
    elif a.action=='restore':r=restore_database(a.source,a.out)
    elif a.action=='integrate':r=integrate(a.source,a.trial,a.out)
    elif a.action in ('load','explain'):r=load_probe(a.url,a.auth_file,a.out,explanation=a.action=='explain')
    elif a.action=='import-scan':
        r=import_scanner(a.source,a.format,a.artifact,a.database_as_of);save(a.out,r)
    else:
        root=Path(a.data);s=Store(root/'platform.sqlite');registry=Registry(root/'models',s)
        r=registry.train(a.idea,json.loads(Path(a.input).read_text()),allow_fixture=a.allow_fixture);save(a.out,r)
    print(json.dumps(clean(r),indent=2,ensure_ascii=False))
if __name__=='__main__':main()
