"""Owned Docker collection and isolated restart trial; never an LLM tool."""
import argparse
import dis
import hashlib
import json
import subprocess
import time
import uuid
from pathlib import Path
from .store import Store,clean,utc
from .scanners import compose_scan,vulnerability_scan

ROOT=Path(__file__).resolve().parents[1]
COMPOSE=['docker','compose','-p','idp-voting-lab','-f',str(ROOT/'lab/compose.json')]

def command(args,timeout=30):
    start=utc();tick=time.monotonic()
    try:
        r=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
        return {'command':args,'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr,'started_at':start,
                'finished_at':utc(),'duration_seconds':time.monotonic()-tick}
    except subprocess.TimeoutExpired:return {'command':args,'returncode':None,'stdout':'','stderr':'deadline exceeded','started_at':start,'finished_at':utc(),'duration_seconds':time.monotonic()-tick}

def isolated_restart():
    identity=uuid.uuid4().hex;name='idp-hard-restart-'+identity
    inspection=command(['docker','image','inspect','redis:7.2-alpine'])
    if inspection['returncode']!=0:return {'status':'blocked','image_check':inspection}
    image=json.loads(inspection['stdout'])[0]['Id'];trace=[];created=False;result={'id':identity,'scope':'owned_disposable_redis_restart','image':image,'trace':trace,'main_services_mutated':False}
    try:
        create=command(['docker','run','-d','--pull=never','--name',name,'--label','idp.hardened.trial='+identity,
            '--network','none','--read-only','--cap-drop=ALL','--security-opt','no-new-privileges','--memory','64m','--cpus','.5',
            '--tmpfs','/tmp:rw,noexec,nosuid,size=16m','--user','10001:10001','--entrypoint','redis-server',image,'--save','','--appendonly','no'])
        trace.append(create);created=create['returncode']==0
        if not created:raise RuntimeError('Disposable trial creation failed')
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            ping=command(['docker','exec',name,'redis-cli','PING'],5)
            if ping['returncode']==0 and 'PONG' in ping['stdout']:break
            time.sleep(.2)
        trace.append(ping)
        if ping['returncode']!=0:raise RuntimeError('Initial Redis trial not healthy')
        stopped_at=utc();trace.append(command(['docker','stop','-t','2',name],10))
        state=command(['docker','inspect',name]);trace.append(state)
        if json.loads(state['stdout'])[0]['State']['Running'] is not False:raise RuntimeError('Stop not observed')
        start=command(['docker','start',name]);trace.append(start)
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            restored=command(['docker','exec',name,'redis-cli','PING'],5)
            if restored['returncode']==0 and 'PONG' in restored['stdout']:break
            time.sleep(.2)
        trace.append(restored)
        if start['returncode']!=0 or restored['returncode']!=0 or 'PONG' not in restored['stdout']:raise RuntimeError('Restart health not verified')
        result.update(status='passed',restoration='isolated_redis_ping_verified',incident_started_at=stopped_at,restored_at=utc(),
            limitations=['One disposable Redis process restart; no Voting App restoration or production side effects demonstrated.'])
    except Exception as exc:
        result.update(status='failed',error=str(exc))
        if created:trace.append(command(['docker','logs',name],10))
    finally:
        if created:
            check=command(['docker','inspect',name]);trace.append(check)
            if check['returncode']==0 and json.loads(check['stdout'])[0]['Config']['Labels'].get('idp.hardened.trial')==identity:
                cleanup=command(['docker','rm','-f',name]);trace.append(cleanup);result['cleanup_verified']=cleanup['returncode']==0
            else:result['cleanup_verified']=False
    return result

HANDLER_TEST='''import app,json,sys,dis,types,hashlib
from pathlib import Path
source=Path(app.__file__).resolve();covered=set();attempts=[]
def trace(frame,event,arg):
    if event=='line' and Path(frame.f_code.co_filename).resolve()==source:covered.add(frame.f_lineno)
    return trace
queue=[]
class Queue:
    def rpush(self,key,value):queue.append((key,json.loads(value)))
app.get_redis=lambda:Queue()
sys.settrace(trace)
with app.app.test_client() as client:
    response=client.get('/')
    attempts.append({'test_id':'get_contract','outcome':'pass' if response.status_code==200 else 'fail'})
    response=client.post('/',data={'vote':'a'})
    valid=response.status_code==200 and queue[-1][0]=='votes' and queue[-1][1]['vote']=='a'
    attempts.append({'test_id':'post_queue_contract','outcome':'pass' if valid else 'fail'})
sys.settrace(None)
code=compile(source.read_text(),str(source),'exec');executable=set()
def walk(c):
    executable.update(line for _,line in dis.findlinestarts(c) if line>0)
    for x in c.co_consts:
        if isinstance(x,types.CodeType):walk(x)
walk(code)
print(json.dumps({'attempts':attempts,'covered_lines':sorted(covered),'executable_lines':sorted(executable),
    'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'scope':'Actual Flask handler with Redis queue double; line tracing starts after import, not full integration coverage'}))
raise SystemExit(0 if all(a['outcome']=='pass' for a in attempts) else 1)
'''

def collect(directory):
    directory=Path(directory)
    if directory.exists():raise FileExistsError('Collection requires a new folder')
    directory.mkdir(parents=True);store=Store(directory/'collection.sqlite');identity=uuid.uuid4().hex
    config=command(COMPOSE+['config','--format','json']);services=command(COMPOSE+['ps','--all','--format','json'])
    logs=command(COMPOSE+['logs','--no-color','--since','5m']);tests=command(COMPOSE+['run','--rm','--no-deps','--pull','never','--entrypoint','python','vote','-c',HANDLER_TEST],60)
    commit=command(['git','-c','safe.directory='+str(ROOT/'voting-app'),'-C',str(ROOT/'voting-app'),'rev-parse','HEAD'])
    images=command(COMPOSE+['images','--format','json']);durations={k:v['duration_seconds'] for k,v in [('config',config),('services',services),('logs',logs),('tests',tests)]}
    from lab.application_checks import journey
    journey_result=journey(trace_queue=True)
    restart=isolated_restart()
    config_value=json.loads(config['stdout']) if config['returncode']==0 else {}
    scan=compose_scan(config_value) if config_value else {'status':'blocked','reason':'Compose config unavailable'}
    vulnerabilities=vulnerability_scan('idp-voting-vote:healthy',directory/'vulnerability-scan.json')
    records={'configuration':config,'service_states':services,'logs':logs,'handler_tests_and_coverage':tests,
        'git_commit':commit,'images':images,'collection_durations':durations,'journey':journey_result,
        'isolated_restart_restoration':restart,'compose_scanner':scan,'vulnerability_scan':vulnerabilities}
    for kind,value in records.items():
        store.event(identity+':'+kind,kind,value,{}, {'scope':'executed_lab_observation','available_at':utc(),'run_id':identity,'truth_review':'not_human_reviewed'})
        (directory/(kind+'.json')).write_text(json.dumps(clean(value),indent=2),encoding='utf-8')
    summary={'run_id':identity,'collected_at':utc(),'journey':journey_result['status'],'isolated_restart':restart['status'],
        'coverage_test_returncode':tests['returncode'],'vulnerability_scan':vulnerabilities['status'],
        'storage':store.integrity(),'scope':'Laboratory observations, not production event history'}
    (directory/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');return summary

def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['collect','restart']);parser.add_argument('--out',required=True)
    args=parser.parse_args()
    if args.action=='collect':result=collect(args.out)
    else:
        result=isolated_restart();Path(args.out).write_text(json.dumps(clean(result),indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
