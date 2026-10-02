"""Submit a unique vote, verify worker/DB and the result's actual Socket.IO stream."""
import time
import uuid
import json
import requests
import socketio
from .common import compose, utc


def journey(vote_port=18080,result_port=18081,timeout=35,trace_queue=False):
    voter='idp'+uuid.uuid4().hex;received=[];client=socketio.Client()
    started=utc();clock=time.perf_counter()
    result=dict(started_at=started,voter_id=voter,status='failed',checks=[],queue_trace_requested=trace_queue)
    paused=False
    try:
        ping=compose('exec','-T','redis','redis-cli','PING',timeout=8)
        result['redis_ping']=ping
        if ping['returncode']!=0 or ping['stdout'].strip()!='PONG':raise RuntimeError('Redis PING failed')
        before=compose('exec','-T','db','psql','-U','postgres','-Atc',"SELECT COUNT(*) FROM votes WHERE vote='a';",timeout=10)
        initial=int(before['stdout'].strip()) if before['returncode']==0 else None
        @client.on('scores')
        def scores(data):
            import json
            received.append(json.loads(data) if isinstance(data,str) else data)
        client.connect(f'http://127.0.0.1:{result_port}',transports=['polling'],wait_timeout=8)
        if trace_queue:
            # Explicit verification only: pause consumption to observe the actual queued vote.
            state=compose('ps','--status','running','--services',timeout=8)
            if 'worker' not in state['stdout'].splitlines():raise RuntimeError('Worker was not running before queue verification')
            stop=compose('stop','worker',timeout=25);result['queue_pause']=stop
            if stop['returncode']!=0:raise RuntimeError('Cannot pause worker for queue verification')
            paused=True
        response=requests.post(f'http://127.0.0.1:{vote_port}/',data={'vote':'a'},cookies={'voter_id':voter},timeout=8)
        result['checks'].append(dict(check='vote_submission',http_status=response.status_code))
        if response.status_code!=200:raise RuntimeError(f'HTTP vote submission failed: {response.status_code}')
        if not trace_queue:
            queue=compose('exec','-T','redis','redis-cli','--raw','LRANGE','votes','0','-1',timeout=8)
            matching=[]
            for line in queue['stdout'].splitlines():
                if line.startswith('{'):
                    item=json.loads(line)
                    if item.get('voter_id')==voter:matching.append(item)
            result['redis_queue_observation']=dict(status=queue['status'],matching_votes=matching,
                note='Absence can mean the running worker has already consumed the vote')
        if trace_queue:
            queue=compose('exec','-T','redis','redis-cli','--raw','LRANGE','votes','0','-1',timeout=8)
            result['redis_queue']=queue
            queued=any(json.loads(line)=={'voter_id':voter,'vote':'a'} for line in queue['stdout'].splitlines() if line.startswith('{'))
            result['checks'].append(dict(check='redis_queued_vote',passed=queue['returncode']==0 and queued))
            if not queued:raise RuntimeError('Submitted voter not observed in Redis queue')
            resume=compose('start','worker',timeout=25);result['queue_resume']=resume
            if resume['returncode']!=0:raise RuntimeError('Cannot resume worker after queue verification')
            paused=False
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            sql=f"SELECT vote FROM votes WHERE id='{voter}';"
            row=compose('exec','-T','db','psql','-U','postgres','-Atc',sql,timeout=8)
            if row['stdout'].strip()=='a' and initial is not None and any(x.get('a',0)>=initial+1 for x in received):
                result.update(status='passed',database_vote='a',socket_scores=received[-1]);break
            time.sleep(.5)
        if result['status']!='passed':result['error']='Vote was not confirmed in both database and result stream'
        worker=compose('logs','--no-color','--since',started,'worker',timeout=8)
        evidence=[line for line in worker['stdout'].splitlines() if f"Processing vote for 'a' by '{voter}'" in line]
        result['worker_evidence']=dict(command=worker['command'],status=worker['status'],matching_logs=evidence)
        result['checks'].append(dict(check='worker_processing',passed=bool(evidence)))
        if result['status']=='passed' and not evidence:result.update(status='failed',error='Database and result observed but matching worker log missing')
    except Exception as e:result['error']=str(e)
    finally:
        if paused:result['queue_resume_on_exit']=compose('start','worker',timeout=25)
        if client.connected:client.disconnect()
    result.update(finished_at=utc(),duration_seconds=time.perf_counter()-clock)
    return result
