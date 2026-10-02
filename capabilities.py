"""Source-based local prototypes. Unknown evidence is never treated as zero."""
from collections import defaultdict, Counter
from datetime import datetime, timezone
from statistics import median
import math
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def timestamp(value):
    if not isinstance(value,str):raise ValueError('Timestamp must be an ISO string with timezone')
    value=datetime.fromisoformat(value.replace('Z','+00:00'))
    if value.tzinfo is None or value.utcoffset() is None:raise ValueError('Explicit timezone required')
    return value.astimezone(timezone.utc)

def result(status,output,evidence=None,limitations=None):
    return {'status':status,'output':output,'evidence':evidence or [],'limitations':limitations or [],'score_type':None,'score':None}

def need(*fields): return result('needs_data',{'required':list(fields)})

def graph(g):
    if not isinstance(g,dict) or not isinstance(g.get('nodes'),dict): raise ValueError('pipeline_graph needs nodes {id: duration}, edges and source')
    nodes={str(k):float(v) for k,v in g['nodes'].items()}
    if any(v<0 or not math.isfinite(v) for v in nodes.values()): raise ValueError('Node durations must be non-negative finite numbers')
    edges=g.get('edges',[]); adj={n:[] for n in nodes}
    for a,b in edges:
        if a not in nodes or b not in nodes: raise ValueError('Edge references an unknown node')
        adj[a].append(b)
    return nodes,adj

def critical_path(g):
    nodes,adj=graph(g); visiting=set(); memo={}
    def longest(n):
        if n in visiting: raise ValueError('Cycle detected: critical path requires a DAG')
        if n in memo:return memo[n]
        visiting.add(n); tails=[longest(c) for c in adj[n]]
        duration,path=max(tails,key=lambda t:t[0]) if tails else (0,[])
        visiting.remove(n); memo[n]=(nodes[n]+duration,[n]+path);return memo[n]
    # Visit all components, so disconnected cycles and longer branches are detected.
    for n in nodes:longest(n)
    mins,path=max(memo.values(),key=lambda t:t[0]) if memo else (0,[])
    return result('computed',{'duration_min':mins,'path':path,'scope':'entire_graph'},limitations=['No resource contention or calendar constraints included'])

def impact(g):
    nodes,adj=graph(g); source=g.get('source')
    if source not in nodes:raise ValueError('source must identify a node')
    visited={source};stack=list(adj[source])
    while stack:
        n=stack.pop()
        if n in visited:continue
        visited.add(n);stack.extend(adj[n])
    return result('computed',{'source':source,'potentially_affected':sorted(visited-{source})},limitations=['Graph reachability describes potential impact, not confirmed causality'])

def when_available(document,decision):
    available=timestamp(document['resolution_available_at'])
    if available<timestamp(document['available_at']):raise ValueError('Resolution availability precedes document availability')
    return available<=decision

def search(p,fix=False):
    docs=p.get('documents'); query=p.get('query_text')
    if not docs or not query:return need('documents [{id,text,resolution?,available_at}]','query_text','decision_at')
    if not p.get('decision_at'):return need('decision_at')
    now=timestamp(p['decision_at'])
    available=[]
    for d in docs:
        if not d.get('available_at'):continue
        when=timestamp(d['available_at'])
        if when<=now and d.get('text') and d.get('id')!=p.get('incident_id'):available.append(d)
    if not available:return result('unknown',{'reason':'No eligible historical documents'})
    v=TfidfVectorizer(ngram_range=(1,2));m=v.fit_transform([d['text'] for d in available]);scores=cosine_similarity(v.transform([query]),m)[0]
    ranked=sorted(zip(available,scores),key=lambda t:t[1],reverse=True)[:5]
    matches=[{'id':d.get('id'),'similarity':round(float(s),4),'text':d['text'],'historical_resolution':d.get('resolution') if fix and d.get('resolution_available_at') and when_available(d,now) else None} for d,s in ranked if s>0]
    r=result('retrieved',{'matches':matches},limitations=['Lexical relevance is not causal confirmation; engineer must validate applicability'])
    r.update(score_type='cosine_text_similarity',score=max((x['similarity'] for x in matches),default=None));return r

def run(aid,p):
    if aid=='4.09':return critical_path(p['pipeline_graph']) if p.get('pipeline_graph') else need('pipeline_graph')
    if aid in ('4.10','4.02'):
        if not p.get('pipeline_graph'):return need('pipeline_graph')
        r=impact(p['pipeline_graph'])
        if aid=='4.02':r['limitations'].append('Blocking semantics and delay propagation are not inferred; edge types and task states are required')
        return r
    if aid in ('1.07','1.08'):return search(p,aid=='1.08')
    if aid=='1.04':
        if 'test_attempts' not in p:return need('test_attempts [{test_id,commit_id,environment_id,outcome}]')
        groups=defaultdict(list)
        for x in p['test_attempts']:groups[(x['test_id'],x['commit_id'],x['environment_id'])].append(x['outcome'])
        suspects=[{'test_id':k[0],'commit_id':k[1],'environment_id':k[2],'outcomes':v} for k,v in groups.items() if 'pass' in v and 'fail' in v]
        return result('suspects',{'suspects':suspects},limitations=['Mixed outcomes are an instability signal; runner, seeds and test order still require review'])
    if aid=='2.02':
        if not p.get('observations'):return need('observations [{id,observed_at,available_at,statement}]','decision_at')
        if not p.get('decision_at'):return need('decision_at')
        now=timestamp(p['decision_at'])
        obs=[]
        for x in p['observations']:
            if not x.get('id') or not x.get('available_at') or not x.get('observed_at'):continue
            available=timestamp(x['available_at']);observed=timestamp(x['observed_at'])
            if observed>available:raise ValueError('Observation occurs after declared availability')
            if available<=now:obs.append(x)
        return result('evidence_dossier',{'facts':sorted(obs,key=lambda x:timestamp(x['observed_at'])),'confirmed_cause':None,'next_step':'Review competing hypotheses with the service owner'},evidence=[x['id'] for x in obs],limitations=['No causal conclusion is generated from correlations'])
    if aid=='2.11':
        if 'feedback' not in p:return need('feedback [{recommendation_id,decision,reason,outcome,version}]')
        return result('descriptive',{'decisions':dict(Counter(x.get('decision','unknown') for x in p['feedback'])),'records':p['feedback']},limitations=['Acceptance is not effectiveness; no policy is learned from acceptance alone'])
    if aid=='3.03':
        if p.get('scan_complete') is not True or 'dependencies' not in p or 'advisories' not in p or not p.get('database_as_of'):return need('dependencies [{ecosystem,name,version}]','advisories [{id,ecosystem,name,affected_versions}]','scan_complete','database_as_of')
        database_at=timestamp(p['database_as_of'])
        decision=timestamp(p['decision_at']) if p.get('decision_at') else datetime.now(timezone.utc)
        if database_at>decision:raise ValueError('Advisory database is not available at decision time')
        if not isinstance(p['dependencies'],list) or not isinstance(p['advisories'],list):raise ValueError('Dependencies and advisories must be lists')
        matches=[];unsupported=[]
        for a in p['advisories']:
            if 'affected_versions' not in a:unsupported.append(a.get('id'));continue
            if not isinstance(a['affected_versions'],list) or not all(isinstance(v,str) for v in a['affected_versions']):raise ValueError('affected_versions must be a list of version strings')
            for d in p['dependencies']:
                if d['ecosystem']==a['ecosystem'] and d['name']==a['name'] and d['version'] in a['affected_versions']:matches.append({'dependency':d,'advisory_id':a['id']})
        return result('review' if matches else 'unknown' if unsupported else 'no_known_match',{'matches':matches,'unsupported_advisories':unsupported,'database_as_of':p['database_as_of']},limitations=['Exact-version matching only; affected ranges, transitive SBOM completeness and freshness policy require a proper scanner'])
    if aid=='3.04':
        if 'expected_config' not in p or 'observed_config' not in p or not p.get('reference_version'):return need('expected_config','observed_config','reference_version')
        def flatten(obj,prefix=''):
            out={}
            if isinstance(obj,dict) and obj:
                for k,v in obj.items():
                    if not isinstance(k,str):raise ValueError('Configuration keys must be strings')
                    path=prefix+'/'+k.replace('~','~0').replace('/','~1')
                    out.update(flatten(v,path))
            else:out[prefix]=obj
            return out
        exp,obs=flatten(p['expected_config']),flatten(p['observed_config']);approved=set(p.get('approved_paths',[]));ignored=set(p.get('ignored_paths',[]))
        diff=[{'path':k,'expected':exp.get(k),'observed':obs.get(k),'expected_present':k in exp,'observed_present':k in obs,'approved':k in approved} for k in sorted(exp.keys()|obs.keys()) if k not in ignored and (k not in exp or k not in obs or json.dumps(exp[k],sort_keys=True,allow_nan=False)!=json.dumps(obs[k],sort_keys=True,allow_nan=False))]
        return result('differences',{'diff':diff,'reference_version':p.get('reference_version'),'path_convention':'JSON Pointer; empty objects preserved; arrays compared atomically'},limitations=['Differences need owner adjudication; approved/ignored paths are exact JSON Pointers supplied by the operator'])
    if aid=='3.05':
        if p.get('scan_complete') is not True or 'iac_findings' not in p:return need('scanner output iac_findings','scan_complete','scanner_version')
        return result('scanner_report',{'findings':p['iac_findings'],'scanner_version':p.get('scanner_version')},limitations=['Consumes scanner findings; does not implement or install Checkov/tfsec'])
    if aid=='3.12':
        if not p.get('decision_at') or not isinstance(p.get('target_context'),dict) or not all(p['target_context'].get(k) for k in ('environment','artifact','procedure')):return need('decision_at','target_context {environment,artifact,procedure}')
        checks=p.get('rollback_checks',{}); required=['artifact','procedure_test','schema_compatibility','dependencies','permissions','health_criteria'];now=timestamp(p['decision_at']);states={}
        for k in required:
            c=checks.get(k,{});state=c.get('passed')
            if type(state) is not bool:state=None
            if not c.get('evidence_id'):state=None
            if c.get('target_context')!=p['target_context']:state=None
            if not all(c.get(t) for t in ('observed_at','available_at','valid_until')):state=None
            else:
                observed,available,expires=(timestamp(c[t]) for t in ('observed_at','available_at','valid_until'))
                if not observed<=available<=now<expires:state=None
            states[k]={'passed':state,'evidence_id':c.get('evidence_id')}
        status='not_ready' if any(x['passed'] is False for x in states.values()) else 'unknown' if any(x['passed'] is None for x in states.values()) else 'ready_for_human_review'
        return result(status,{'checks':states},limitations=['Readiness is not a probability of restoration'])
    if aid=='3.06':
        if 'changed_lines' not in p or 'covered_lines' not in p:return need('changed_lines {file:[lines]}','covered_lines {file:[lines]}')
        gaps={f:sorted(set(lines)-set(p['covered_lines'].get(f,[]))) for f,lines in p['changed_lines'].items()}
        return result('coverage_gaps',{'uncovered_changed_lines':{f:v for f,v in gaps.items() if v}},limitations=['Requires executable lines and matching run/version; line coverage does not prove assertion quality'])
    if aid=='4.03':
        history=p.get('baseline_values',[]);value=p.get('observed_value')
        if not history or value is None:return need('baseline_values from earlier comparable time windows','observed_value')
        m=median(history);mad=median(abs(v-m) for v in history);delta=abs(value-m);threshold=max(float(p.get('minimum_delta',0)),3*1.4826*mad)
        r=result('anomaly_signal' if delta>threshold else 'within_baseline',{'median':m,'MAD':mad,'value':value,'threshold':threshold},limitations=['Robust threshold only; seasonality, persistence and episode deduplication must be configured'])
        r.update(score_type='absolute_deviation',score=delta);return r
    if aid=='4.04':
        if 'runs' not in p or not p.get('period_start') or not p.get('period_end'):return need('runs [{pipeline_type,status,duration_min,finished_at}]','period_start','period_end')
        start,end=timestamp(p['period_start']),timestamp(p['period_end'])
        if start>=end:raise ValueError('period_start must precede period_end')
        groups=defaultdict(list);excluded=Counter()
        for x in p['runs']:
            if not x.get('finished_at'):excluded['unfinished_or_missing_timestamp']+=1;continue
            finished=timestamp(x['finished_at'])
            if not start<=finished<end:excluded['outside_period']+=1;continue
            if x.get('status') not in ('success','failed','cancelled'):excluded['unsupported_status']+=1;continue
            duration=float(x['duration_min'])
            if duration<0 or not math.isfinite(duration):raise ValueError('Invalid run duration')
            groups[x['pipeline_type']].append({**x,'duration_min':duration})
        return result('descriptive',{'period_start':start.isoformat(),'period_end':end.isoformat(),'excluded':dict(excluded),'population':'completed runs in [period_start, period_end)','by_type':{k:{'count':len(v),'failures':sum(x['status']=='failed' for x in v),'median_duration_min':median(x['duration_min'] for x in v)} for k,v in groups.items()}},limitations=['Descriptive results only; periods and composition must be comparable'])
    return need('Objective-specific historical data and implementation contract','See CONTRACTS.md; this capability does not have a justified real-data model yet')
