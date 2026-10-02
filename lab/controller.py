"""Owns mutations, Docker actions and private scenario references, never agent tools."""
import argparse
import json
import platform
import shutil
import socket
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from .common import APP, LAB, WORK, PRIVATE, RUNS, RESULTS, ROOT, PROJECT, BATCH, utc, save, read, sha, command, docker, compose

SCENARIOS={
    'healthy':('none','application'), 'bad-dependency':('dependency','build'),
    'failing-test':('test','tests'), 'flaky-test':('test','tests'),
    'redis-config':('configuration','application'), 'worker-stop':('infrastructure','application'),
    'broken-release':('code','application'), 'slow-stage':('none','pipeline'),
    'incomplete':('unknown','redacted')}


def require_prepared():
    if not (PRIVATE/'source.json').exists():raise RuntimeError('Run prepare first')


def prepare():
    if not APP.exists():raise RuntimeError('Missing voting-app checkout; clone the documented repository first')
    if (PRIVATE/'active.json').exists():raise RuntimeError('Restore the active injection before prepare')
    for folder in (PRIVATE,RUNS,RESULTS,LAB/'.docker'):folder.mkdir(parents=True,exist_ok=True)
    if WORK.exists():
        if not (WORK/'.idp-owned').exists():raise RuntimeError('Refusing to overwrite an unowned worktree')
    else:WORK.mkdir()
    (WORK/'.idp-owned').write_text(PROJECT,encoding='utf-8')
    for name in ('vote','worker','result'):
        shutil.copytree(APP/name,WORK/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','node_modules'))
    vote=WORK/'vote'/'app.py'
    original=vote.read_text(encoding='utf-8')
    needle='Redis(host="redis", db=0, socket_timeout=5)'
    if needle not in original:raise RuntimeError('Unsupported upstream Redis implementation; inspect the pinned source')
    vote.write_text(original.replace(needle,'Redis(host=os.getenv("IDP_REDIS_HOST", "redis"), db=0, socket_timeout=5)'),encoding='utf-8')
    commit=command(['git','-c',f'safe.directory={APP}','-C',str(APP),'rev-parse','HEAD'])
    if commit['returncode']!=0:raise RuntimeError(commit['stderr'])
    config={'services':{
        'vote':{'build':{'context':str(WORK/'vote'),'target':'final'},'image':'idp-voting-vote:healthy','ports':['127.0.0.1:18080:80'],
                'environment':{'IDP_REDIS_HOST':'redis'},'depends_on':{'redis':{'condition':'service_healthy'}},
                'healthcheck':{'test':['CMD','curl','-f','http://localhost/'],'interval':'5s','timeout':'3s','retries':20}},
        'result':{'build':{'context':str(WORK/'result')},'image':'idp-voting-result:healthy','ports':['127.0.0.1:18081:80'],
                  'depends_on':{'db':{'condition':'service_healthy'}},'healthcheck':{'test':['CMD','curl','-f','http://localhost/'],'interval':'5s','timeout':'3s','retries':20}},
        'worker':{'build':{'context':str(WORK/'worker')},'image':'idp-voting-worker:healthy',
                  'depends_on':{'redis':{'condition':'service_healthy'},'db':{'condition':'service_healthy'}}},
        'redis':{'image':'redis:7.2-alpine','healthcheck':{'test':['CMD','redis-cli','ping'],'interval':'3s','timeout':'2s','retries':30}},
        'db':{'image':'postgres:15-alpine','environment':{'POSTGRES_USER':'postgres','POSTGRES_PASSWORD':'postgres'},
              'volumes':['db-data:/var/lib/postgresql/data'],'healthcheck':{'test':['CMD-SHELL','pg_isready -U postgres'],'interval':'3s','timeout':'2s','retries':30}}},
        'volumes':{'db-data':{}}}
    save(LAB/'compose.json',config);save(PRIVATE/'base-compose.json',config)
    tracked=['vote/app.py','vote/requirements.txt']
    save(PRIVATE/'base-files.json',{name:(WORK/name).read_text(encoding='utf-8') for name in tracked})
    save(PRIVATE/'source.json',dict(repository='https://github.com/dockersamples/example-voting-app',commit=commit['stdout'].strip(),
        prepared_at=utc(),adaptation='Redis host configurable via IDP_REDIS_HOST in owned copy only',project=PROJECT,batch=BATCH,python_executable=sys.executable,execution_platform=sys.platform))
    save(LAB/'provenance.json',read(PRIVATE/'source.json'))
    return read(PRIVATE/'source.json')


def doctor():
    import ctypes
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ('total','available','page','free_page','virtual','free_virtual','extended')]
    info=dict(collected_at=utc(),os=platform.platform(),python=sys.version,python_executable=sys.executable,
        git=command(['git','--version'],10),docker_client=docker('version','--format','{{json .}}',timeout=15),
        compose=docker('compose','version',timeout=15),docker_engine=docker('info','--format','{{json .}}',timeout=15),
        disk_free_bytes=shutil.disk_usage(ROOT).free,local_models=[])
    if sys.platform=='win32':
        m=Memory();m.length=ctypes.sizeof(m)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):info.update(ram_total_bytes=m.total,ram_available_bytes=m.available)
    elif Path('/proc/meminfo').exists():
        memory={line.split(':')[0]:int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith(('MemTotal:','MemAvailable:'))}
        info.update(ram_total_bytes=memory.get('MemTotal'),ram_available_bytes=memory.get('MemAvailable'))
    info['ports']={}
    for port in (8000,18080,18081,11434,1234):
        with socket.socket() as s:s.settimeout(.3);info['ports'][str(port)]=s.connect_ex(('127.0.0.1',port))==0
    info['model_executables']={k:shutil.which(k) for k in ('ollama','llama-server','lmstudio')}
    info['execution_platform']=sys.platform
    info['batch']=BATCH
    info['docker_context']=docker('context','show',timeout=10)
    info['docker_endpoint']=docker('context','inspect',timeout=10)
    if sys.platform=='win32':
        backend=Path.home()/'AppData'/'Local'/'Docker'/'log'/'host'/'com.docker.backend.exe.log'
        try:
            errors=[line for line in backend.read_text(encoding='utf-8',errors='replace').splitlines() if 'engine failed to start' in line or 'Hyper-V is not supported' in line or 'NotAvailable' in line and 'Hyper-V' in line]
            info['docker_startup_errors']=errors[-5:]
        except OSError as e:info['docker_startup_log_error']=str(e)
    import urllib.request
    for name,url in [('ollama','http://127.0.0.1:11434/api/tags'),('local_openai_compatible','http://127.0.0.1:1234/v1/models')]:
        try:
            with urllib.request.urlopen(url,timeout=2) as response:info['local_models'].append({'engine':name,'response':json.loads(response.read())})
        except Exception as e:info['local_models'].append({'engine':name,'status':'unavailable','error':str(e)})
    save(RESULTS/'environment.json',info);return info


def inject(name,split='evaluation'):
    require_prepared()
    if name not in SCENARIOS:raise ValueError('Unknown controller scenario')
    if (PRIVATE/'active.json').exists():raise RuntimeError('An injection is active: restore before another injection')
    run_id=uuid.uuid4().hex;cat,phase=SCENARIOS[name]
    record=dict(run_id=run_id,scenario=name,expected_category=cat,expected_phase=phase,split=split,
        injected_at=utc(),commit=read(PRIVATE/'source.json')['commit'],attempt=1,batch=BATCH,execution_platform=sys.platform,python_executable=sys.executable)
    config=read(PRIVATE/'base-compose.json')
    if name=='bad-dependency':
        (WORK/'vote'/'requirements.txt').write_text('Flask==0.0.0\nRedis\ngunicorn\n',encoding='utf-8')
    elif name=='redis-config':config['services']['vote']['environment']['IDP_REDIS_HOST']='missing-redis'
    elif name=='broken-release':
        file=WORK/'vote'/'app.py';body=file.read_text(encoding='utf-8')
        file.write_text(body.replace("if request.method == 'POST':","if request.method == 'POST':\n        if os.getenv('IDP_RELEASE_BROKEN') == '1':\n            raise RuntimeError('Vote handler unavailable')"),encoding='utf-8')
        config['services']['vote']['image']='idp-voting-vote:trial'
        config['services']['vote']['environment']['IDP_RELEASE_BROKEN']='1'
    save(LAB/'compose.json',config);save(PRIVATE/'active.json',record)
    save(PRIVATE/'references'/f'{run_id}.json',record)
    return dict(run_id=run_id,status='injected',private_reference='controller/references/'+run_id+'.json')


def collect_services(since):
    state=compose('ps','--all','--format','json',timeout=15)
    logs=compose('logs','--no-color','--timestamps','--since',since,timeout=15)
    stopped=False
    try:
        parsed=json.loads(state['stdout']);parsed=parsed if isinstance(parsed,list) else [parsed]
    except ValueError:
        try:parsed=[json.loads(line) for line in state['stdout'].splitlines() if line.strip()]
        except ValueError:parsed=[]
    stopped=any(x.get('Service')=='worker' and x.get('State') in ('exited','stopped') for x in parsed)
    return dict(status='observed' if state['returncode']==0 else 'missing',state=state['stdout'],
        summary='worker stopped' if stopped else 'service state collected',
        logs=logs['stdout'],collection_errors=[state['stderr'],logs['stderr']])


def changes():
    diffs=[]
    for path in ('vote/app.py','vote/requirements.txt'):
        d=command(['git','diff','--no-index','--',str(APP/path),str(WORK/path)],15)
        diffs.append(d['stdout'])
    base=read(PRIVATE/'base-compose.json');actual=read(LAB/'compose.json')
    return dict(status='observed',commit=read(PRIVATE/'source.json')['commit'],patch='\n'.join(diffs),
        configuration_changes=[dict(path='/services/vote/environment/IDP_REDIS_HOST',before=base['services']['vote']['environment']['IDP_REDIS_HOST'],
            after=actual['services']['vote']['environment']['IDP_REDIS_HOST'])])


def run_pipeline():
    require_prepared()
    if not (PRIVATE/'active.json').exists():raise RuntimeError('Inject a scenario first')
    ref=read(PRIVATE/'active.json');rid=ref['run_id'];name=ref['scenario'];view=RUNS/rid/'view';view.mkdir(parents=True,exist_ok=True)
    started=utc();stages=[];record=dict(run_id=rid,attempt=ref['attempt'],commit=ref['commit'],started_at=started,
        incident_origin='controlled_injection',stages=stages,status='running',application_status='not_executed')
    save(view/'initial.json',dict(run_id=rid,decision_at=utc(),pipeline_status='running',application_status='not_executed'))
    # Actual file and subprocess consultations; expected labels never enter the view.
    checks=command([sys.executable,'-m','unittest','test_regressions','test_audit3','lab.test_lab'],120)
    stages.append(dict(name='verification',**checks))
    script=(LAB/'controlled_test.py').read_text(encoding='utf-8')
    mode='persistent' if name=='failing-test' else 'unstable' if name=='flaky-test' else 'healthy'
    probe=PRIVATE/'probe.py';probe.write_text(script.replace("MODE = 'healthy'",f"MODE = '{mode}'"),encoding='utf-8')
    check=command([sys.executable,str(probe)],15);stages.append(dict(name='tests',**check))
    try:tests=json.loads(check['stdout'])
    except ValueError:tests={'status':'missing','error':check['stderr']}
    tests.update(artifact_sha256=sha(probe),environment=dict(python=sys.version,seed=34),observed_at=check['finished_at'])
    save(view/'tests.json',tests);save(view/'git_changes.json',changes())
    if checks['returncode']!=0:record.update(status='failed',failure_phase='verification')
    elif check['returncode']!=0:record.update(status='failed',failure_phase='tests')
    elif name=='incomplete':record.update(status='unknown',failure_phase='redacted')
    else:
        if name=='slow-stage':
            delay=command([sys.executable,'-c','import time; time.sleep(3)'],10);stages.append(dict(name='intentional_delay',**delay))
        engine=docker('info','--format','{{.ServerVersion}}',timeout=15);stages.append(dict(name='engine_check',**engine))
        if engine['returncode']!=0:record.update(status='blocked',failure_phase='environment')
        else:
            build=compose('--progress','plain','build',timeout=900);stages.append(dict(name='build',**build))
            if build['returncode']!=0:record.update(status='failed',failure_phase='build')
            else:
                deploy=compose('up','-d','--wait','--wait-timeout','100',timeout=150);stages.append(dict(name='deployment',**deploy))
                if deploy['returncode']!=0:record.update(status='failed',failure_phase='deployment')
                else:
                    if name=='worker-stop':stages.append(dict(name='controlled_action',**compose('stop','worker',timeout=25)))
                    from .application_checks import journey
                    app=journey(timeout=12 if name=='worker-stop' else 30);save(view/'application.json',app)
                    stages.append(dict(name='application',**app));record.update(application_status=app['status'],status=app['status'],failure_phase=None if app['status']=='passed' else 'application')
    if record.get('failure_phase') not in ('tests','verification','redacted','environment'):save(view/'services.json',collect_services(started))
    else:save(view/'services.json',dict(status='missing',reason='Service evidence not collected for this phase'))
    engine_available=any(s['name']=='engine_check' and s.get('returncode')==0 for s in stages)
    if engine_available:
        images=compose('images','--format','json',timeout=15);save(view/'images.json',images)
        record['images_evidence']='view/images.json'
    # Only development incidents recorded earlier may enter the corpus.
    history=[]
    for f in sorted((PRIVATE/'history').glob('*.json')) if (PRIVATE/'history').exists() else []:
        doc=read(f)
        historic_id=doc.get('source_run_id')
        reference=PRIVATE/'references'/f'{historic_id}.json'
        historic_run=RUNS/str(historic_id)/'pipeline.json'
        if not reference.exists() or not historic_run.exists():continue
        from .evaluation import eligibility
        if not eligibility(read(reference),read(historic_run))[0]:continue
        if doc.get('source_run_id')!=rid and doc.get('independent_group')!=name:
            history.append({k:v for k,v in doc.items() if k!='independent_group'})
    save(view/'history.json',dict(documents=history,status='observed' if history else 'missing'))
    public_logs={'status':'observed','entries':[dict(stage=s['name'],stdout=s.get('stdout',''),stderr=s.get('stderr',''),
        result=s.get('status'),error=s.get('error'),duration_seconds=s.get('duration_seconds')) for s in stages]}
    if name=='incomplete':
        public_logs={'status':'observed','entries':[{'stage':'application','error':'A check did not return enough information'}]}
        for filename in ('tests.json','git_changes.json','services.json','history.json'):save(view/filename,dict(status='missing',reason='Evidence intentionally unavailable to diagnostic consumer'))
    save(view/'run_logs.json',public_logs)
    record.update(finished_at=utc(),decision_at=utc())
    save(view/'initial.json',dict(run_id=rid,decision_at=record['decision_at'],pipeline_status=record['status'],application_status=record['application_status']))
    save(RUNS/rid/'pipeline.json',record)
    save(PRIVATE/'active.json',{**ref,'executed':True})
    return record


def restore(check_app=False):
    require_prepared();active=read(PRIVATE/'active.json') if (PRIVATE/'active.json').exists() else None
    started=utc();clock=time.perf_counter()
    for path,body in read(PRIVATE/'base-files.json').items():(WORK/path).write_text(body,encoding='utf-8')
    save(LAB/'compose.json',read(PRIVATE/'base-compose.json'))
    checks={path:(WORK/path).read_text(encoding='utf-8')==body for path,body in read(PRIVATE/'base-files.json').items()}
    result=dict(started_at=started,source_restoration='passed' if all(checks.values()) else 'failed',source_checks=checks,status='source_only',docker_restoration='not_executed')
    if check_app:
        engine=docker('info','--format','{{.ServerVersion}}',timeout=15)
        if engine['returncode']==0:
            deploy=compose('up','-d','--wait','--wait-timeout','100',timeout=150);result['deployment']=deploy
            result['docker_restoration']=deploy['status']
            if deploy['returncode']==0:
                from .application_checks import journey
                result['application']=journey();result['status']=result['application']['status']
            else:result['status']='failed'
        else:result.update(status='blocked',docker_restoration='blocked',engine=engine)
    result.update(finished_at=utc(),duration_seconds=time.perf_counter()-clock)
    if active:save(RUNS/active['run_id']/'restoration.json',result)
    if (PRIVATE/'active.json').exists():(PRIVATE/'active.json').unlink()
    return result


def adaptations(run_id):
    import capabilities as cap
    view=RUNS/run_id/'view';pipeline=read(RUNS/run_id/'pipeline.json');results={}
    config=read(view/'git_changes.json') if (view/'git_changes.json').exists() else {}
    if config.get('configuration_changes'):
        change=config['configuration_changes'][0]
        results['3.04']=cap.run('3.04',dict(expected_config={'redis_host':change['before']},observed_config={'redis_host':change['after']},reference_version=pipeline['commit']))
    tests=read(view/'tests.json')
    if tests.get('attempts'):
        attempts=[{**a,'commit_id':pipeline['commit'],'environment_id':tests['artifact_sha256']} for a in tests['attempts']]
        results['1.04']=cap.run('1.04',dict(test_attempts=attempts))
    durations={s['name']:s.get('duration_seconds',0)/60 for s in pipeline['stages']}
    nodes=list(durations)
    graph={'nodes':durations,'edges':list(zip(nodes,nodes[1:])),'source':nodes[0]} if nodes else None
    results['4.09']=cap.run('4.09',{'pipeline_graph':graph}) if graph else {'status':'needs_data'}
    results['4.09']['limitations'].append('Observed serial execution graph, retrospective duration; not a pre-run ETA')
    service_graph={'source':'redis','nodes':{'redis':0,'vote':0,'worker':0,'db':0,'result':0},
        'edges':[['redis','vote'],['redis','worker'],['db','worker'],['db','result']]}
    results['4.10']=cap.run('4.10',{'pipeline_graph':service_graph})
    results['4.10']['limitations'].append('Service operational dependencies, distinct from CI step precedence; owner-supplied static graph')
    checks={};observed=pipeline['finished_at'];decision=pipeline['decision_at']
    expires=(datetime.fromisoformat(decision)+timedelta(hours=1)).isoformat()
    images=read(view/'images.json') if (view/'images.json').exists() else {}
    try:
        image_records=json.loads(images.get('stdout','[]'))
        image_records=image_records if isinstance(image_records,list) else [image_records]
    except ValueError:image_records=[]
    healthy=next((x for x in image_records if x.get('Repository')=='idp-voting-vote' and x.get('Tag')=='healthy'),None)
    image_id=healthy.get('ID') if healthy else None
    image_ok=images.get('returncode')==0 and bool(image_id)
    target=dict(environment=PROJECT,artifact=image_id or 'unverified:idp-voting-vote:healthy',procedure='compose-return-to-healthy-v1')
    # Most safety preconditions have not been independently verified. Preserve unknowns.
    checks['artifact']=dict(passed=True if image_ok else None,evidence_id='images.json' if image_ok else None,
        target_context=target,observed_at=observed,available_at=observed,valid_until=expires)
    results['3.12']=cap.run('3.12',dict(decision_at=decision,target_context=target,rollback_checks=checks))
    results['3.12']['limitations'].append('Only image observation is checked; procedure, schema, rights, dependencies and health evidence are not certified')
    save(RUNS/run_id/'capabilities.json',results);return results


def diagnostics(run_id):
    if len(run_id)!=32 or any(c not in '0123456789abcdef' for c in run_id):raise ValueError('run_id must be an opaque hexadecimal UUID')
    adaptations(run_id)
    from .agent import diagnose
    outputs={}
    for policy in ('baseline','agent'):
        outputs[policy]=diagnose(RUNS/run_id/'view',policy)
        save(RUNS/run_id/f'{policy}.json',outputs[policy])
    return outputs


def execute(name,split='evaluation'):
    injection=inject(name,split);rid=injection['run_id']
    try:
        record=run_pipeline();diagnostics(rid)
        from .evaluation import eligibility
        if split=='development' and record['status'] in ('failed','passed') and eligibility(read(PRIVATE/'active.json'),record)[0]:
            logs=read(RUNS/rid/'view'/'run_logs.json')
            save(PRIVATE/'history'/f'{rid}.json',dict(id=rid,source_run_id=rid,split='development',
                independent_group=name,
                available_at=utc(),text=json.dumps(logs,ensure_ascii=False)[:6000],
                resolution='Controller restored the laboratory; verify individual restoration record before reuse'))
        return record
    finally:restore(check_app=name in ('healthy','bad-dependency','redis-config','worker-stop','broken-release','slow-stage'))


def main():
    p=argparse.ArgumentParser(description='Local IDP laboratory controller (never an agent tool)')
    p.add_argument('action',choices=['prepare','doctor','start','verify','inject','run','diagnose','restore','suite','evaluate','stop'])
    p.add_argument('--scenario',choices=list(SCENARIOS),default='healthy');p.add_argument('--split',choices=['development','evaluation'],default='evaluation')
    p.add_argument('--run-id');p.add_argument('--check-app',action='store_true');p.add_argument('--offline',action='store_true')
    p.add_argument('--policy',choices=['existing','llm'],default='existing');p.add_argument('--model',default='qwen2.5:3b')
    p.add_argument('--ollama-url',default='http://127.0.0.1:11434');p.add_argument('--llm-timeout',type=float,default=150)
    a=p.parse_args()
    if a.action=='prepare':out=prepare()
    elif a.action=='doctor':out=doctor()
    elif a.action=='inject':out=inject(a.scenario,a.split)
    elif a.action=='run':out=run_pipeline();diagnostics(out['run_id'])
    elif a.action=='diagnose':
        rid=a.run_id or (read(PRIVATE/'active.json')['run_id'] if (PRIVATE/'active.json').exists() else None)
        if not rid:raise ValueError('Provide --run-id or an active run')
        if a.policy=='llm':
            if not isinstance(rid,str) or len(rid)!=32 or any(c not in '0123456789abcdef' for c in rid):raise ValueError('Opaque run ID required')
            from .llm import diagnose_llm
            out=diagnose_llm(RUNS/rid/'view',a.model,a.ollama_url,timeout=a.llm_timeout)
            path=RESULTS/'standalone'/rid/a.model.replace(':','_')/'llm.json';attempt=1
            while path.exists():
                attempt+=1;path=path.with_name(f'llm-{attempt}.json')
            save(path,out)
        else:out=diagnostics(rid)
    elif a.action=='restore':out=restore(a.check_app)
    elif a.action=='start':
        require_prepared();out=dict(build=compose('--progress','plain','build',timeout=900));
        if out['build']['returncode']==0:out['deployment']=compose('up','-d','--wait','--wait-timeout','100',timeout=150)
        save(RESULTS/'start.json',out)
    elif a.action=='verify':
        from .application_checks import journey
        out=journey(trace_queue=True)
        save(RESULTS/'verify.json',out)
    elif a.action=='stop':out=compose('down',timeout=60) # Never remove volumes or resources from other projects.
    elif a.action=='suite':
        names=['failing-test','flaky-test','incomplete'] if a.offline else list(SCENARIOS)
        out=[]
        for name in names:
            print(f'Executing {name}',file=sys.stderr,flush=True)
            record=execute(name,a.split);out.append(record)
            restoration=read(RUNS/record['run_id']/'restoration.json')
            print(json.dumps(dict(scenario=name,run_id=record['run_id'],status=record['status'],failure_phase=record.get('failure_phase'),restoration=restoration['status'])),file=sys.stderr,flush=True)
        save(RESULTS/'suite.json',dict(batch=BATCH,finished_at=utc(),runs=out))
        from .evaluation import evaluate
        evaluate()
    else:
        from .evaluation import evaluate
        out=evaluate()
    print(json.dumps(out,indent=2,ensure_ascii=False))
    if a.action=='verify' and out.get('status')!='passed':sys.exit(1)
    if a.action=='start' and (out['build']['returncode']!=0 or out.get('deployment',{}).get('returncode')!=0):sys.exit(1)


if __name__=='__main__':main()
