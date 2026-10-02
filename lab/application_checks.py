"""Submit a unique vote, verify worker/DB and the result's actual Socket.IO stream."""
import time
import uuid
import requests
import socketio
from .common import compose, utc


def journey(vote_port=18080,result_port=18081,timeout=35):
    voter='idp'+uuid.uuid4().hex;received=[];client=socketio.Client()
    started=utc();clock=time.perf_counter()
    result=dict(started_at=started,voter_id=voter,status='failed',checks=[])
    try:
        before=compose('exec','-T','db','psql','-U','postgres','-Atc',"SELECT COUNT(*) FROM votes WHERE vote='a';",timeout=10)
        initial=int(before['stdout'].strip()) if before['returncode']==0 else None
        @client.on('scores')
        def scores(data):
            import json
            received.append(json.loads(data) if isinstance(data,str) else data)
        client.connect(f'http://127.0.0.1:{result_port}',transports=['polling'],wait_timeout=8)
        response=requests.post(f'http://127.0.0.1:{vote_port}/',data={'vote':'a'},cookies={'voter_id':voter},timeout=8)
        result['checks'].append(dict(check='vote_submission',http_status=response.status_code))
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            sql=f"SELECT vote FROM votes WHERE id='{voter}';"
            row=compose('exec','-T','db','psql','-U','postgres','-Atc',sql,timeout=8)
            if row['stdout'].strip()=='a' and initial is not None and any(x.get('a',0)>=initial+1 for x in received):
                result.update(status='passed',database_vote='a',socket_scores=received[-1]);break
            time.sleep(.5)
        if result['status']!='passed':result['error']='Vote was not confirmed in both database and result stream'
        result['checks'].append(dict(check='worker_processing',result='confirmed by database' if result.get('database_vote') else 'not confirmed'))
    except Exception as e:result['error']=str(e)
    finally:
        if client.connected:client.disconnect()
    result.update(finished_at=utc(),duration_seconds=time.perf_counter()-clock)
    return result
