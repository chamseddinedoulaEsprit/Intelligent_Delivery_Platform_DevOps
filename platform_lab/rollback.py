"""Operator-only version rollback rehearsal on the explicitly named Voting App."""
import argparse
import json
from pathlib import Path
from .laboratory import command,COMPOSE
from .ops import save
from .store import utc
from lab.application_checks import journey

def run(out):
    out=Path(out)
    if out.exists():raise FileExistsError('Preserve rollback attempts; choose a new folder')
    out.mkdir(parents=True);result={'started_at':utc(),'scope':'idp-voting-lab vote service only','trace':[]}
    state=command(COMPOSE+['ps','-q','vote'])
    if state['returncode']!=0 or not state['stdout'].strip():raise RuntimeError('Owned vote container unavailable')
    inspection=command(['docker','inspect',state['stdout'].strip()]);before=json.loads(inspection['stdout'])[0]
    labels=before['Config']['Labels']
    if labels.get('com.docker.compose.project')!='idp-voting-lab' or labels.get('com.docker.compose.service')!='vote':raise RuntimeError('Wrong resource scope')
    trial=command(['docker','image','inspect','idp-voting-vote:trial'])
    if trial['returncode']!=0:raise RuntimeError('Previously built trial image unavailable; no build or pull attempted')
    bad=json.loads(trial['stdout'])[0]['Id'];healthy=before['Image']
    baseline=journey();result['baseline']=baseline
    if baseline['status']!='passed':save(out/'result.json',result);raise RuntimeError('Baseline journey must pass')
    save(out/'trial.compose.json',{'services':{'vote':{'image':bad,'environment':{'IDP_RELEASE_BROKEN':'1'}}}})
    save(out/'restore.compose.json',{'services':{'vote':{'image':healthy}}})
    try:
        deploy=command(COMPOSE+['-f',str(out/'trial.compose.json'),'up','-d','--no-build','--pull','never','--wait','--wait-timeout','60','vote'],90)
        result['trace'].append(deploy)
        if deploy['returncode']!=0:raise RuntimeError('Trial deployment failed')
        result['injected_journey']=journey(timeout=10)
        result['failure_observed']=result['injected_journey']['status']=='failed'
    except Exception as exc:result['error']=str(exc)
    finally:
        restored=command(COMPOSE+['-f',str(out/'restore.compose.json'),'up','-d','--no-build','--pull','never','--wait','--wait-timeout','60','vote'],90)
        result['trace'].append(restored)
        result['restored_journey']=journey(trace_queue=True) if restored['returncode']==0 else {'status':'blocked'}
        finalid=command(COMPOSE+['ps','-q','vote'])
        final=command(['docker','inspect',finalid['stdout'].strip()]) if finalid['stdout'].strip() else None
        result['restored_original_image']=bool(final and final['returncode']==0 and json.loads(final['stdout'])[0]['Image']==healthy)
        result.update(original_image=healthy,trial_image=bad,finished_at=utc(),
            status='passed' if result.get('failure_observed') and result['restored_journey']['status']=='passed' and result['restored_original_image'] else 'failed')
        save(out/'result.json',result)
    return {'status':result['status'],'failure_observed':result.get('failure_observed'),
        'restoration':result['restored_journey']['status'],'original_image_restored':result['restored_original_image']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();print(json.dumps(run(a.out),indent=2))
