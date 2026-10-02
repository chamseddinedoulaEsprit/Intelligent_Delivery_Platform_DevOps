"""Adaptive deterministic tool agent. No LLM inference or cloud calls are claimed."""
import re
import time
from pathlib import Path
import hashlib
import capabilities
from .common import read, utc

MODEL_VERSION='deterministic-tool-policy-v1'
SIGNATURES=[('dependency',r'No matching distribution|Could not find a version|ResolutionImpossible'),
            ('test',r'AssertionError|FAILED \(|test_failed'),
            ('code',r'RuntimeError:|SyntaxError:|Traceback'),
            ('configuration',r'Error .* connecting to|Name or service not known|ConnectionError|redis.*connection'),
            ('infrastructure',r'worker.*(exited|stopped)|cannot connect to.*docker|docker.*Access is denied')]


class ReadOnlyTools:
    """Explicit file allowlist. No method can read controller state or execute commands."""
    FILES={'read_run_logs':'run_logs.json','read_test_reports':'tests.json',
           'read_git_changes':'git_changes.json','read_service_state':'services.json',
           'search_incidents':'history.json','compare_configuration':'git_changes.json'}

    def __init__(self, view, budget=7):
        self.view=Path(view).resolve();self.budget=budget;self.trace=[];self.seen={}
        if (self.view/'initial.json').resolve().parent!=self.view:raise ValueError('Initial evidence must remain inside the view')
        self.initial=read(self.view/'initial.json')

    def call(self,name,query=''):
        if name not in self.FILES:raise ValueError('Tool is not allowed')
        if len(self.trace)>=self.budget:raise RuntimeError('Tool budget exhausted')
        started=utc();clock=time.perf_counter();path=self.view/self.FILES[name]
        if path.resolve().parent!=self.view:raise ValueError('Evidence must remain inside the view')
        data=read(path) if path.exists() else {'status':'missing','reason':'Evidence not collected'}
        if name=='search_incidents' and data.get('documents'):
            data=capabilities.run('1.07',dict(documents=data['documents'],query_text=query,
                decision_at=self.initial['decision_at'],incident_id=self.initial['run_id']))
        if name=='compare_configuration':
            expected={};observed={}
            for change in data.get('configuration_changes',[]):
                for target,key in ((expected,'before'),(observed,'after')):
                    cursor=target;parts=change['path'].lstrip('/').split('/')
                    for part in parts[:-1]:cursor=cursor.setdefault(part.replace('~1','/').replace('~0','~'),{})
                    cursor[parts[-1].replace('~1','/').replace('~0','~')]=change[key]
            data=capabilities.run('3.04',dict(expected_config=expected,observed_config=observed,reference_version=data.get('commit','snapshot'))) if data.get('configuration_changes') else {'status':'missing','reason':'No observed configuration pair'}
        self.trace.append(dict(tool=name,query=query if name=='search_incidents' else None,
            started_at=started,duration_seconds=time.perf_counter()-clock,evidence_ref=self.FILES[name],status=data.get('status','observed')))
        self.seen[self.FILES[name]]=data
        return data


def text(data):
    if isinstance(data,dict):return '\n'.join(text(v) for v in data.values())
    if isinstance(data,list):return '\n'.join(text(v) for v in data)
    return str(data)


def diagnose(view,policy='agent',budget=7):
    tools=ReadOnlyTools(view,budget);started=utc();clock=time.perf_counter()
    logs=tools.call('read_run_logs');tests={};changes={};services={}
    logtext=text(logs)
    if policy=='baseline' or re.search(r'test|AssertionError|FAILED',logtext,re.I):tests=tools.call('read_test_reports')
    if policy=='baseline' or re.search(r'build|pip|Traceback|redis|HTTP|error|failed',logtext,re.I):changes=tools.call('read_git_changes')
    if policy=='baseline' or re.search(r'HTTP|vote|worker|redis|timeout|service|application',logtext,re.I):services=tools.call('read_service_state')
    combined=logtext+'\n'+text(tests)+'\n'+text(services)
    category='unknown';arguments=[];contradictions=[]
    for name,pattern in SIGNATURES:
        found=re.search(pattern,combined,re.I)
        if found:category=name;arguments=[found.group(0)];break
    # Adaptive policy can resolve a traceback using the actual patch / service observations.
    if policy=='agent':
        patch=text(changes)
        if 'IDP_REDIS_HOST' in patch and 'missing-redis' in patch:category='configuration';arguments=['Observed Redis host change to missing-redis']
        elif 'RuntimeError' in patch:category='code';arguments=['Observed code change raising RuntimeError']
        elif 'worker' in text(services) and re.search(r'"State":\s*"exited"|worker stopped',text(services),re.I):
            category='infrastructure';arguments=['Worker is stopped in the service evidence']
        elif tests.get('attempts') and {x['outcome'] for x in tests['attempts']}=={'pass','fail'}:
            category='test';arguments=['Repeated identical test artifact has mixed outcomes']
        elif tools.initial.get('application_status')=='passed' and tools.initial.get('pipeline_status')=='passed':
            category='none';arguments=['Observed application and pipeline checks passed'];contradictions=['Success does not exclude unobserved defects']
    elif tools.initial.get('application_status')=='passed' and tools.initial.get('pipeline_status')=='passed':category='none'
    snippets=[]
    for filename,data in tools.seen.items():
        body=text(data)
        if body and data.get('status')!='missing':snippets.append(dict(statement=body[:700],evidence_ref=filename,kind='observed_excerpt'))
    query=' '.join(arguments) if arguments else combined[:400]
    history=tools.call('search_incidents',query=query or 'insufficient diagnostic evidence')
    missing=[]
    if category=='unknown':missing=['Discriminating test, log, patch or service evidence'];contradictions.append('Available evidence does not establish a category')
    if any(v.get('status')=='missing' for v in tools.seen.values()):missing.append('Some requested evidence was not collected')
    hypotheses=[] if category in ('unknown','none') else [dict(category=category,arguments=arguments,
        evidence_refs=list(tools.seen.keys()),contradictions=contradictions,confirmed=False)]
    return dict(policy=policy,model_version=MODEL_VERSION if policy=='agent' else 'signature-baseline-v1',
        policy_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        engine='deterministic_tool_agent' if policy=='agent' else 'documented_signatures',
        proposed_category=category,observations=snippets,hypotheses=hypotheses,
        similar_incidents=history.get('output',{}).get('matches',[]),
        next_check='Obtain the missing run/service evidence before proposing remediation' if missing else 'Have the service owner verify the hypothesis and restoration evidence',
        missing_information=missing,abstained=category=='unknown',confirmed_cause=None,
        tool_trace=tools.trace,tool_calls=len(tools.trace),started_at=started,duration_seconds=time.perf_counter()-clock,
        limitations=['Deterministic adaptive policy, not an LLM','Read-only evidence snapshot; no remediation tools','No probability or causal guarantee'])
