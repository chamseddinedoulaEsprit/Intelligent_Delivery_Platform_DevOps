"""Hardened entry point; preserved numeric demo is not a prediction service."""
import copy
from pathlib import Path
from delivery_agents.operations import compute, FEATURES
from delivery_agents.validation import missing, outcome, eligible, instant, number
from .contracts import validate_input,validate_output

def execute(aid,p,*,store=None,audit_path=None,registry=None):
    p,contract=validate_input(aid,p)
    if contract['missing']:
        r=missing(*contract['missing']);r['data']['unknown_fields']=contract['unknown_fields']
    elif aid in FEATURES:
        # Fitting per request is retained only in the old fixture demo.
        r=registry.predict(aid,p) if registry else missing('A separately trained, versioned and eligible registered model')
    elif aid=='2.02':
        rows,excluded=eligible(p['observations'],p['decision_at'])
        rows.sort(key=lambda r:instant(r['observed_at']))
        ids={r['id'] for r in rows}
        contradictions=[{'observation_id':r['id'],'contradicts':i} for r in rows for i in r.get('contradicts',[]) if i in ids]
        r=outcome('evidence_dossier',{'facts':rows,'excluded':excluded,'hypotheses':p.get('hypotheses',[]),
                    'contradictions':contradictions,'confirmed_cause':None},limitations=['Chronology and declared contradictions do not establish causality.'])
    elif aid=='2.03':
        safe=copy.deepcopy(p)
        for c in safe['components']:c.pop('contradiction_signatures',None)
        r=compute(aid,safe,audit_path=audit_path)
        rows,_=eligible(p['logs'],p['decision_at'])
        components={c['location']:c for c in p['components']}
        for location in r['data']['ranked_locations']:
            c=components[location['location']]
            contradictory=[{'evidence_id':row['id'],'signature':s} for row in rows for s in c.get('contradiction_signatures',[]) if s.lower() in row['text'].lower()]
            location['contradictions']=contradictory
            location['net_signature_count']=len(location['matched_signatures'])-len({x['signature'] for x in contradictory})
        r['data']['ranked_locations'].sort(key=lambda x:x['net_signature_count'],reverse=True)
        if r['data']['ranked_locations'] and all(x['net_signature_count']<=0 for x in r['data']['ranked_locations']):r['decision']='unknown'
    elif aid=='4.03':
        r=compute(aid,p,audit_path=audit_path)
        if r['status']!='needs_data':
            required=p.get('persistence_count',1);previous,excluded=eligible(p.get('recent_values',[]),p['decision_at'])
            values=[number(x['value']) for x in sorted(previous,key=lambda x:instant(x['available_at'])) if x['context']==p['context']]
            deviations=[abs(v-r['data']['median'])>r['data']['threshold'] for v in values]+[r['decision']=='anomaly_signal']
            enough=len(deviations)>=required
            persistent=enough and all(deviations[-required:])
            r['data'].update(persistence_count=required,persistence_satisfied=persistent,recent_excluded=excluded)
            if not enough:r=missing('Enough comparable preceding observations to establish persistence')
            elif r['decision']=='anomaly_signal' and not persistent:r['decision']='transient_deviation'
            elif persistent and store:
                episode=p.get('episode_id')
                if not episode:r=missing('Explicit episode_id for persistent-alert deduplication')
                else:
                    receipt=store.event('alert:'+p['context']+':'+episode,'anomaly_episode',{'episode_id':episode,'context':p['context']},
                        {'signal':'anomaly_signal'},{'scope':'lab' if p.get('_fixture') else 'unverified_input'})
                    r['data']['deduplicated']=receipt['duplicate']
                    if receipt['duplicate']:r['decision']='duplicate_episode'
    else:
        legacy=copy.deepcopy(p);legacy.pop('runtime_trial_id',None)
        r=compute(aid,legacy,audit_path=audit_path)
        if aid=='2.07' and p.get('runtime_trial_id'):
            trial=store.observation(p['runtime_trial_id']) if store else None
            if not trial or trial['kind']!='isolated_restart_restoration':
                r=missing('Owned controller observation for runtime_trial_id')
            elif instant(trial['created_at'])>instant(p['decision_at']):
                r=missing('Runtime trial available before decision')
            else:
                raw=trial['raw'];r['data']['runtime_trial']={'id':trial['id'],'scope':raw.get('scope'),
                    'status':raw.get('status'),'restoration':raw.get('restoration'),'cleanup_verified':raw.get('cleanup_verified'),
                    'available_at':trial['created_at'],'source_truth_verified':False}
                r['limitations'].append('Attached trial tests a disposable Redis restart, not this JSON change or Voting App restoration.')
    if r['decision']=='needs_data':r['status']='needs_data'
    r=validate_output(r,aid)
    return {'computed':r,'contract':contract,'schema_version':'contracts-v1','execution_scope':'hardened_local_lab',
            'source_verified':False,'authorizes_execution':False}

def example(aid):
    from delivery_agents.examples import example as old
    p=old(aid)
    p['source_context']={'run_id':'fixture-run-'+aid,'attempt_id':'fixture-attempt-1',
        'commit_id':p.get('commit_id','fixture-commit'),'artifact_id':'fixture-artifact','environment_id':'fixture-lab'}
    if aid=='1.04':
        attempt=p['test_attempts'][0]
        p['source_context'].update(commit_id=attempt['commit_id'],artifact_id=attempt['artifact_id'],environment_id=attempt['environment_id'])
    if aid=='4.01':p.pop('deadline',None) # Deadline belongs to the distinct SLA contract.
    if aid in FEATURES:
        for item in [p['features'],*[r['features'] for r in p['history']]]:
            for k in item:
                if 'rate' in k:item[k]=min(item[k]/10,1.)
                if 'coverage_pct' in k:item[k]=min(item[k]*10,100.)
    if aid=='4.03':p['episode_id']='fixture-episode'
    if aid=='2.14':
        from .store import clean
        p['event']=clean(p['event'])
    return p
