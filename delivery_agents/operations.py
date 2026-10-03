"""Bounded specialist tools. No tool executes a proposed remediation."""
import copy
import json
import re
from collections import Counter, defaultdict, deque
from datetime import timedelta
from statistics import median
import numpy as np
from .catalog import SPECS
from .validation import canonical, digest, eligible, instant, lookup, missing, number, outcome, records


FEATURES = {
 '1.02': ('changed_files','prior_module_failure_rate','runner_load','workflow_changed','dependency_changes'),
 '3.01': ('changed_files','test_failure_count','changed_line_coverage_pct','prior_deployment_failure_rate','config_diff_count'),
 '3.02': ('module_churn','prior_confirmed_defect_rate','complexity_delta','changed_line_coverage_pct'),
 '2.06': ('rollback_test_age_hours','schema_change_count','prior_rollback_restoration_rate','incident_age_min'),
}


def historical(p, key):
    return eligible(records(p[key], key), p['decision_at'])


def classify(p):
    rows, excluded = historical(p, 'logs')
    text = '\n'.join(str(x.get('text','')) for x in rows).lower()
    rules = {
        'configuration': r'db index is out of range|invalid (?:configuration|port)|misconfigured|configuration mismatch|wrong endpoint',
        'dependency': r'no matching distribution|could not resolve dependency|dependency conflict|version solving failed',
        'infrastructure': r'oomkilled|no space left on device|container .* stopped|service .* stopped',
        'tests': r'assertionerror|assertion failed|test .* failed',
        'code': r'syntaxerror|nameerror|undefined variable',
    }
    hits = {k:[x.get('id') for x in rows if re.search(v,str(x.get('text','')).lower())] for k,v in rules.items()}
    hits = {k:v for k,v in hits.items() if v}
    decision = next(iter(hits)) if len(hits)==1 else 'unknown'
    return outcome(decision, {'matches':hits,'excluded':excluded,'phase':p.get('phase','unknown')},
        limitations=['Rule-supported mechanism, not a trained classifier or confirmed root cause.',
                     'A generic traceback or connection refusal alone does not distinguish code, configuration and infrastructure.'])


def supervised(aid, p):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import balanced_accuracy_score, brier_score_loss
    names = FEATURES[aid]
    if any(k not in p['features'] for k in names): return missing(*names)
    query = [number(p['features'][k],k) for k in names]
    rows, excluded = historical(p,'history')
    clean=[]; seen=set()
    for r in rows:
        if not all(r.get(k) for k in ('id','group_id','decision_at','features_available_at','label_available_at')):
            raise ValueError('Historical labels need IDs, groups and feature/label availability timestamps')
        if r['id'] in seen: raise ValueError('Duplicate historical ID')
        seen.add(r['id'])
        if r['group_id']==p.get('group_id') or instant(r['label_available_at'])>instant(p['decision_at']): continue
        if not instant(r['features_available_at'])<=instant(r['decision_at'])<instant(r['label_available_at'])<=instant(r['available_at']):
            raise ValueError('Historical feature/label chronology is invalid')
        if instant(r['decision_at'])>=instant(p['decision_at']): continue
        if type(r.get('label')) is not int or r['label'] not in (0,1): raise ValueError('Verified binary labels must be 0 or 1')
        clean.append(r)
    clean.sort(key=lambda r:instant(r['decision_at']))
    cut=int(len(clean)*.75); train,test=clean[:cut],clean[cut:]
    testgroups={r['group_id'] for r in test}; train=[r for r in train if r['group_id'] not in testgroups]
    if len(train)<12 or len(test)<4 or len({r['label'] for r in train})<2 or len({r['label'] for r in test})<2:
        return missing('At least 12 eligible training and 4 later test rows, both classes, disjoint groups')
    boundary=min(instant(r['decision_at']) for r in test)
    train=[r for r in train if instant(r['label_available_at'])<boundary]
    if len(train)<12 or len({r['label'] for r in train})<2: return missing('Enough training labels available before holdout decisions')
    def matrix(rs): return [[number(r['features'][k],k) for k in names] for r in rs]
    model=make_pipeline(StandardScaler(),LogisticRegression(C=1,random_state=42,max_iter=300))
    model.fit(matrix(train),[r['label'] for r in train])
    scores=model.predict_proba(matrix(test))[:,1]; y=[r['label'] for r in test]
    score=float(model.predict_proba([query])[0,1])
    return outcome('scored',{'class_score':score,'score_type':'uncalibrated_logistic_output','features':list(names),
        'training_rows':len(train),'holdout_rows':len(test),'training_groups':sorted({r['group_id'] for r in train}),
        'holdout_groups':sorted(testgroups),'holdout_balanced_accuracy':float(balanced_accuracy_score(y,scores>=.5)),
        'holdout_brier':float(brier_score_loss(y,scores)),'training_digest':digest(train),
        'excluded':excluded,'data_provenance':p.get('provenance','user_supplied_unverified')},
        limitations=['Local fixed-hyperparameter baseline; no calibration or production effectiveness demonstrated.',
                     'Semantic correctness of labels and provenance requires human review. Synthetic holdout scores do not measure business performance.'])


def survival(p):
    rows,excluded=historical(p,'incidents'); samples=[]; now=instant(p['decision_at'])
    for r in rows:
        start=instant(r['started_at']); end=instant(r['restored_at']) if r.get('restored_at') else now
        if end>now: end=now
        if end<start: raise ValueError('Negative incident duration')
        event=bool(r.get('restored_at')) and instant(r['restored_at'])<=now
        samples.append(((end-start).total_seconds()/60,event))
    if not samples:return missing('Eligible restored and right-censored incidents')
    age=number(p.get('incident_age_min',0),minimum=0); s=1.;curve=[]
    for t in sorted({d for d,e in samples}):
        risk=sum(d>=t for d,e in samples); events=sum(d==t and e for d,e in samples)
        s*=1-events/risk;curve.append((t,s))
    at_age=next((s for t,s in reversed(curve) if t<=age),1.)
    remaining=next((t-age for t,s in curve if t>age and at_age>0 and s/at_age<=.5),None)
    return outcome('estimated' if remaining is not None else 'unresolved_tail',{'remaining_median_min':remaining,
        'at_risk_at_age':sum(d>age for d,e in samples),'censored':sum(not e for d,e in samples),
        'events':sum(e for d,e in samples),'survival_curve':curve,'excluded':excluded},
        limitations=['Kaplan-Meier estimate assumes comparable incidents and non-informative censoring; no precision guarantee.'])


def policy(action, policy, decision_at):
    required=('kind','environment','parameters','destructive','reversible')
    unknown=[k for k in required if k not in action]
    if unknown:return {'decision':'needs_data','reasons':unknown}
    if type(action['destructive']) is not bool or type(action['reversible']) is not bool:raise ValueError('Action flags must be booleans')
    reasons=[]
    if action['kind'] not in policy.get('allowed_kinds',[]):reasons.append('kind_not_allowed')
    if action['environment'] not in policy.get('allowed_environments',[]):reasons.append('environment_not_allowed')
    allowed=policy.get('allowed_parameters',{}).get(action['kind'],{})
    for k,v in action['parameters'].items():
        if k not in allowed or v not in allowed[k]:reasons.append('parameter_not_allowed:'+k)
    if reasons:return {'decision':'denied','reasons':reasons}
    approval_needed=action['destructive'] or not action['reversible'] or action['environment'] in policy.get('approval_environments',[])
    if approval_needed:
        a=action.get('approval',{}); bound={k:v for k,v in action.items() if k!='approval'}
        valid=(a.get('action_digest')==digest(bound) and a.get('reviewer') and a.get('issued_at') and a.get('expires_at') and
               instant(a['issued_at'])<=instant(decision_at)<instant(a['expires_at']))
        return {'decision':'approved_for_review' if valid else 'approval_required','reasons':['Approval identity must be verified by an external authenticated actuator.']}
    return {'decision':'eligible_for_review','reasons':[]}


def graph(p, require_duration=True):
    g=p['pipeline_graph']; raw=g['nodes']
    if not isinstance(raw,dict) or len(raw)>200:raise ValueError('Graph requires at most 200 named nodes')
    nodes={k:(v if isinstance(v,dict) else {'duration_min':v}) for k,v in raw.items()}
    edges=[]; adj={k:[] for k in nodes}; parents={k:[] for k in nodes}
    for e in g.get('edges',[]):
        a,b=(e['from'],e['to']) if isinstance(e,dict) else e
        kind=e.get('kind','unknown') if isinstance(e,dict) else 'unknown'
        if a not in nodes or b not in nodes:raise ValueError('Unknown graph node')
        if (a,b,kind) in edges:continue
        edges.append((a,b,kind));adj[a].append(b);parents[b].append(a)
    degree={k:len(v) for k,v in parents.items()};q=deque(k for k,v in degree.items() if not v);order=[]
    while q:
        n=q.popleft();order.append(n)
        for c in adj[n]:
            degree[c]-=1
            if not degree[c]:q.append(c)
    if len(order)!=len(nodes):raise ValueError('Cycle detected: scheduling requires a DAG')
    if require_duration:
        for n in nodes:number(nodes[n]['duration_min'],n,0)
    return g,nodes,edges,adj,parents,order


def critical(p, durations=None):
    g,nodes,edges,adj,parents,order=graph(p,durations is None)
    d=durations or {k:number(v['duration_min'],k,0) for k,v in nodes.items()}; finish={};path={}
    for n in order:
        prev=max(parents[n],key=lambda k:finish[k]) if parents[n] else None
        finish[n]=d[n]+(finish[prev] if prev else 0);path[n]=(path[prev] if prev else [])+[n]
    end=max(finish,key=finish.get) if finish else None; total=finish.get(end,0);latest={}
    for n in reversed(order):latest[n]=min((latest[c] for c in adj[n]),default=total)-d[n]
    return {'duration_min':total,'path':path.get(end,[]),'slack_min':{n:round(latest[n]-(finish[n]-d[n]),8) for n in nodes}}


def forecast(p):
    g,nodes,*_=graph(p,False); rows,excluded=historical(p,'duration_history'); by=defaultdict(list)
    for r in rows:
        if r.get('context')!=p.get('context'):continue
        if not r.get('finished_at') or instant(r['finished_at'])>instant(r['available_at']):raise ValueError('Duration must be available after completion')
        by[r['node']].append(number(r['duration_min'],minimum=0))
    options={}
    for n,node in nodes.items():
        state=node.get('state','pending');age=number(node.get('elapsed_min',0),minimum=0)
        if state=='completed':options[n]=[0];continue
        if state not in ('pending','running'):return None,missing('Forecastable state for '+n)
        samples=[v-age for v in by[n] if v>age] if state=='running' else by[n]
        if len(samples)<3:return None,missing('At least 3 eligible comparable durations for '+n)
        options[n]=samples
    rng=np.random.default_rng(42)
    draws=[critical(p,{n:float(rng.choice(v)) for n,v in options.items()})['duration_min'] for _ in range(256)]
    return draws,outcome('forecast',{'remaining_p50_min':float(np.quantile(draws,.5)),
        'remaining_p90_min':float(np.quantile(draws,.9)),'samples':256,'excluded':excluded},
        limitations=['Empirical resampling; independent stages, unlimited parallel resources, no calendar constraints.',
                     'Quantiles have no demonstrated out-of-sample coverage.'])


def compute(aid,p,*,audit_path=None):
    if aid not in SPECS:raise ValueError('Unknown idea')
    if not isinstance(p,dict):raise ValueError('Input must be an object')
    canonical(p)
    absent=[k for k in ('decision_at',*SPECS[aid].required) if k not in p or p[k] is None]
    if absent:return missing(*absent)
    instant(p['decision_at'])
    if aid in FEATURES:return supervised(aid,p)
    if aid=='1.01':return classify(p)
    if aid=='1.03':return survival(p)
    if aid=='1.04':
        rows,excluded=historical(p,'test_attempts');groups=defaultdict(set)
        keys=('test_id','commit_id','environment_id','artifact_id','seed','order_id')
        incomplete=0
        for r in rows:
            if any(k not in r for k in keys):incomplete+=1;continue
            if r['outcome'] not in ('pass','fail'):continue
            groups[tuple(str(r[k]) for k in keys)].add(r['outcome'])
        suspects=[dict(zip(keys,k)) for k,v in groups.items() if v=={'pass','fail'}]
        return outcome('suspected_flaky' if suspects else 'insufficient_controls' if incomplete else 'no_mixed_outcomes',
            {'suspects':suspects,'incomplete_attempts':incomplete,'excluded':excluded},limitations=['Mixed outcomes require reproduction before confirming flaky behavior.'])
    if aid in ('1.07','1.08'):
        import capabilities
        try:r=capabilities.search(p,aid=='1.08')
        except ValueError as e:
            if 'empty vocabulary' not in str(e):raise
            return missing('Searchable historical text')
        matches=r['output'].get('matches',[])
        if aid=='1.08':matches=[m for m in matches if m.get('historical_resolution')]
        return outcome('recommendations' if aid=='1.08' and matches else 'retrieved' if matches else 'needs_data',
            {'matches':matches},status='computed' if matches else 'needs_data',limitations=r['limitations']+['Human must check applicability; no generated patch is executed.'])
    if aid=='1.09':
        rows,excluded=historical(p,'commits');symptoms=set(p['symptom_files'])
        ranked=[{'commit':r['id'],'overlap':sorted(symptoms & set(r.get('files',[])))} for r in rows]
        ranked=sorted(ranked,key=lambda r:len(r['overlap']),reverse=True)
        return outcome('candidates',{'ranked':ranked,'next_reproduction':next((r['commit'] for r in ranked if r['overlap']),None),'excluded':excluded},limitations=['File overlap is not culpability; controlled reproduction or bisect is required.'])
    if aid=='2.01':
        a=p['action'];checks=p['checks']
        for k in ('destructive','reversible'):
            if type(a.get(k)) is not bool:return missing('Boolean action.'+k)
        required=('preconditions','backup','restoration_test','scope_verified')
        known={k:checks.get(k) if type(checks.get(k)) is bool else None for k in required}
        flags=[k for k,v in known.items() if v is False]
        tier='high' if a['destructive'] or not a['reversible'] or flags else 'unknown' if None in known.values() else 'bounded'
        return outcome(tier,{'risk_tier':tier,'checks':known,'evidence_completeness':sum(v is not None for v in known.values())/len(known),'success_probability':None},limitations=['Policy heuristic; evidence completeness is not confidence in successful repair.'])
    if aid=='2.02':
        rows,excluded=historical(p,'observations')
        return outcome('evidence_dossier',{'facts':rows,'excluded':excluded,'confirmed_cause':None,'hypotheses':p.get('hypotheses',[])},limitations=['Supplied hypotheses remain unverified; causal confirmation requires a controlled intervention.'])
    if aid=='2.03':
        rows,excluded=historical(p,'logs'); text='\n'.join(str(r.get('text','')) for r in rows).lower();rank=[]
        for c in records(p['components'],'components'):
            hits=[t for t in c.get('signatures',[]) if t.lower() in text]
            if hits:rank.append({'location':c['location'],'matched_signatures':hits,'evidence_ids':[r.get('id') for r in rows if any(t.lower() in str(r.get('text','')).lower() for t in hits)]})
        rank.sort(key=lambda r:len(r['matched_signatures']),reverse=True)
        return outcome('localized' if rank else 'unknown',{'ranked_locations':rank,'excluded':excluded},limitations=['Evidence matching ranks investigation targets; it does not prove causality.'])
    if aid in ('2.04','2.09'):
        r=policy(p['action'],p['policy'],p['decision_at']);return outcome(r.pop('decision'),r,limitations=['Supplied approvals are not authenticated; the agent has no actuator.'])
    if aid=='2.08':
        accepted=[];rejected=[]
        for c in records(p['candidates'],'candidates'):
            r=policy(c,p['policy'],p['decision_at'])
            if r['decision'] not in ('eligible_for_review','approved_for_review'):
                rejected.append({'id':c['id'],**r});continue
            accepted.append({'id':c['id'],'reversible':c['reversible'],'support_count':len(set(c.get('evidence_ids',[]))),'estimated_cost':number(c.get('estimated_cost',0),minimum=0)})
        accepted.sort(key=lambda c:(not c['reversible'],-c['support_count'],c['estimated_cost'],c['id']))
        return outcome('ranked' if accepted else 'no_admissible_action',{'ranked':accepted,'rejected':rejected},limitations=['Ranking heuristic; evidence IDs and cost estimates require operator review.'])
    if aid=='2.07':
        state=copy.deepcopy(p['state']);before=digest(state)
        for c in records(p['changes'],'changes'):
            path=c['path']; exists,old=lookup(state,path)
            if not exists or not path:raise ValueError('Simulation supports replacement of existing dictionary paths only')
            parent,_,key=path.rpartition('/');_,node=lookup(state,parent);node[key.replace('~1','/').replace('~0','~')]=c['value']
        checks=[]
        for a in records(p['assertions'],'assertions'):
            exists,value=lookup(state,a['path']);checks.append({'path':a['path'],'passed':exists and canonical(value)==canonical(a['equals'])})
        if not checks:return missing('Nonempty simulation assertions')
        return outcome('simulation_passed' if all(x['passed'] for x in checks) else 'simulation_failed',{'before_digest':before,'after_digest':digest(state),'simulated_state':state,'checks':checks,'scope':'configuration_copy'},limitations=['Actual isolated configuration simulation only; application restoration and side effects are not validated.'])
    if aid=='2.11':
        rows,excluded=historical(p,'feedback');groups=defaultdict(list)
        for r in rows:groups[(r['context'],r['action_kind'])].append(r)
        learned=[]
        for (context,kind),rs in groups.items():
            verified=[r for r in rs if type(r.get('restored')) is bool and r.get('outcome_available_at') and instant(r['outcome_available_at'])<=instant(p['decision_at'])]
            learned.append({'context':context,'action_kind':kind,'observations':len(rs),'acceptance_fraction':sum(r.get('accepted') is True for r in rs)/len(rs),'verified_outcomes':len(verified),'verified_restorations':sum(r['restored'] for r in verified)})
        return outcome('preferences_learned',{'contextual_preferences':learned,'excluded':excluded},limitations=['Empirical preferences only, subject to selection bias; no automatic policy modification.'])
    if aid=='2.14':
        from .audit import append
        if audit_path is None:return missing('Trusted runtime audit destination')
        return outcome('audited',append(audit_path,p['event'],p['decision_at']),limitations=['Hash chain detects modification against its current head; not tamper-proof external storage.'])
    if aid=='3.03':
        scan=p['scan'];pol=p['policy'];now=instant(p['decision_at'])
        if scan.get('complete') is not True or not all(scan.get(k) for k in ('scanner','version','artifact','available_at','database_as_of')):return missing('Complete versioned scanner report with artifact and database timestamp')
        if not instant(scan['database_as_of'])<=instant(scan['available_at'])<=now:raise ValueError('Scanner chronology invalid')
        age=(now-instant(scan['database_as_of'])).total_seconds()/3600
        if age>number(pol.get('max_database_age_hours',24),minimum=0):return missing('Fresh vulnerability database')
        findings=records(scan['findings'],'findings');blocked=[];unknown=[]
        for f in findings:
            if f.get('severity') not in ('UNKNOWN','LOW','MEDIUM','HIGH','CRITICAL'):raise ValueError('Unsupported severity')
            if f.get('severity')=='UNKNOWN':unknown.append(f)
            if f.get('severity') in pol.get('blocked_severities',['HIGH','CRITICAL']):blocked.append(f)
        return outcome('blocked' if blocked else 'unknown' if unknown else 'no_policy_violation',{'blocked':blocked,'unknown':unknown,'artifact':scan['artifact'],'scanner':scan['scanner']},limitations=['Evaluates supplied scanner output; does not claim to have scanned an artifact.'])
    if aid in ('3.04','3.12'):
        import capabilities
        r=capabilities.run(aid,p);return outcome(r['status'],r['output'],limitations=r['limitations'])
    if aid=='3.05':
        findings=[];unknown=[]
        for r in records(p['iac_resources'],'iac_resources'):
            t=r['type'];v=r.get('properties',{});rid=r['id']
            if t=='security_group':
                if 'ingress' not in v:unknown.append(rid);continue
                for rule in v['ingress']:
                    if rule.get('cidr') in ('0.0.0.0/0','::/0') and number(rule.get('from_port',0))<=22<=number(rule.get('to_port',65535)):findings.append({'resource':rid,'rule':'public_ssh'})
            elif t=='storage':
                for field,bad in (('public',True),('encrypted',False)):
                    if type(v.get(field)) is not bool:unknown.append(rid+':'+field)
                    elif v[field] is bad:findings.append({'resource':rid,'rule':field})
            else:unknown.append(rid)
        return outcome('misconfiguration' if findings else 'unknown' if unknown else 'no_scoped_violation',{'findings':findings,'unsupported_or_missing':unknown},limitations=['Bounded analyzer for normalized security-group and storage resources only; not a complete IaC scanner.'])
    if aid=='3.06':
        if p['commit_id']!=p['coverage_commit_id']:return missing('Coverage for the same commit')
        def lines(v):
            if not isinstance(v,list) or any(type(n) is not int or n<1 for n in v):raise ValueError('Executable line numbers must be positive integers')
            return set(v)
        gaps={};unknown=[]
        for f,ls in p['changed_lines'].items():
            changed=lines(ls)
            if f not in p['covered_lines']:unknown.append(f);continue
            gaps[f]=sorted(changed-lines(p['covered_lines'][f]))
        return outcome('unknown' if unknown else 'coverage_gaps' if any(gaps.values()) else 'covered',{'uncovered_changed_lines':gaps,'missing_coverage_files':unknown},limitations=['Executable-line coverage does not prove assertion quality.'])
    if aid=='4.09':return outcome('critical_path',critical(p),limitations=['DAG model assumes no resource contention.'])
    if aid in ('4.01','4.05'):
        draws,r=forecast(p)
        if draws is None:return r
        if aid=='4.05':
            left=(instant(p['deadline'])-instant(p['decision_at'])).total_seconds()/60
            r['decision']='sla_estimate';r['data']['estimated_breach_fraction']=sum(d>left for d in draws)/len(draws)
            r['limitations'].append('Empirical tail frequency, not a calibrated incident probability.')
        return r
    if aid in ('4.02','4.10'):
        g,nodes,edges,adj,parents,order=graph(p,False);source=g.get('source')
        if source not in nodes:raise ValueError('Graph needs a source node')
        seen={source};queue=[source]
        while queue:
            for c in adj[queue.pop()]:
                if c not in seen:seen.add(c);queue.append(c)
        blocked={n for n,v in nodes.items() if v.get('state') in ('failed','blocked')}
        for n in order:
            for a,b,kind in edges:
                if b==n and a in blocked and kind=='hard' and nodes[n].get('cached_input_valid') is not True:blocked.add(n)
        potential=sorted(seen-{source})
        return outcome('impact_mapped' if aid=='4.10' else 'propagated',{'potentially_affected':potential,
            'blocked_by_hard_dependencies':sorted(blocked-{source}),'unknown_edges':[(a,b) for a,b,k in edges if k not in ('hard','soft')],
            'owners':{n:nodes[n].get('owner') for n in potential},'observed_unhealthy':[n for n in potential if nodes[n].get('state')=='failed']},limitations=['Potential reachability is not confirmed impact; blocking depends on supplied edge semantics and cache validity.'])
    if aid=='4.03':
        rows,excluded=historical(p,'history');vals=[number(r['value']) for r in rows if r.get('context')==p['context']]
        if len(vals)<5:return missing('At least 5 prior comparable context observations')
        value=number(p['observed_value']);m=median(vals);mad=median(abs(v-m) for v in vals)
        threshold=max(number(p.get('minimum_delta',0),minimum=0),3*1.4826*mad)
        return outcome('anomaly_signal' if abs(value-m)>threshold else 'within_baseline',{'median':m,'MAD':mad,'threshold':threshold,'value':value,'eligible_count':len(vals),'excluded':excluded},limitations=['Deviation signal, not a failure probability; persistence and seasonal validation remain required.'])
    if aid=='4.04':
        rows,excluded=historical(p,'runs');start,end=instant(p['period_start']),instant(p['period_end'])
        if not start<end<=instant(p['decision_at']):raise ValueError('Reporting period must end by the decision')
        groups=defaultdict(list);seen=set();counts=Counter()
        for r in rows:
            if r['id'] in seen:counts['duplicate']+=1;continue
            seen.add(r['id'])
            if not r.get('finished_at'):counts['open']+=1;continue
            if not start<=instant(r['finished_at'])<end:counts['outside_period']+=1;continue
            if instant(r['finished_at'])>instant(r['available_at']):raise ValueError('Run cannot finish after availability')
            if r['status'] not in ('success','failed','cancelled'):counts['unsupported_status']+=1;continue
            number(r['duration_min'],minimum=0);groups[r['pipeline_type']].append(r)
        cohorts={}
        for k,rs in groups.items():
            c=Counter(r['status'] for r in rs);den=c['success']+c['failed']
            cohorts[k]={'count':len(rs),'statuses':dict(c),'failure_rate_excluding_cancelled':c['failed']/den if den else None,'median_duration_min':median(r['duration_min'] for r in rs)}
        return outcome('descriptive',{'cohorts':cohorts,'excluded':excluded,'other_counts':dict(counts)},limitations=['Descriptive analysis; no large-scale throughput or causal trend claim.'])
    raise AssertionError('Unimplemented registered idea '+aid)
