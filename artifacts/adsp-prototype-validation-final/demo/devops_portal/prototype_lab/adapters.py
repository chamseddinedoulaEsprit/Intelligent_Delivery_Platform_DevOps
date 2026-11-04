"""Fixed sample inputs and reuse of existing engines. No fitting or test-set reads."""
import copy,hashlib,json
from .catalog import IDEAS,ROOT

def _coverage(covered,coverage_commit='demo-commit'):
    return {'decision_at':'2026-10-03T12:00:00Z','commit_id':'demo-commit','coverage_commit_id':coverage_commit,
        'changed_lines':{'demo/app.py':[10,11,12]},'covered_lines':{'demo/app.py':covered},'synthetic':True}

def _dag(test_min,lint=None):
    g={'source':'build','nodes':{'build':{'duration_min':10},'test':{'duration_min':test_min},'release':{'duration_min':3}},
       'edges':[{'from':'build','to':'test','kind':'hard'},{'from':'test','to':'release','kind':'hard'}]}
    if lint:
        g['nodes']['lint']={'duration_min':lint}
        g['edges']+=[{'from':'build','to':'lint','kind':'hard'},{'from':'lint','to':'release','kind':'hard'}]
    return {'decision_at':'2026-10-03T12:00:00Z','pipeline_graph':g,'synthetic':True}

# Local variants: the shared portfolio scenarios for 3.06/4.09 need a real report or GitHub access.
LOCAL={
 '3.06':[('primary','Lignes modifiées partiellement couvertes',_coverage([10,12]),'Une ligne modifiée (11) n’est pas couverte.'),
         ('covered','Toutes les lignes couvertes',_coverage([10,11,12]),'Aucun trou de couverture sur les lignes modifiées.'),
         ('other-commit','Rapport d’un autre commit',_coverage([10,11,12],'old-commit'),'Rapport non lié au commit : refus, pas de résultat inventé.')],
 '4.09':[('primary','Chaîne séquentielle',_dag(8),'build → test → release : un seul chemin.'),
         ('parallel','Lint en parallèle, plus long',_dag(8,15),'Le chemin critique passe par lint ; test a de la marge.'),
         ('slow-tests','Tests très lents',_dag(30,15),'Le chemin critique repasse par test.')],
}

def choices(idea):
    """(key,label,input,purpose) per scenario. 'primary' and 'missing' stay stable aliases."""
    if idea not in IDEAS:raise ValueError('unknown_fixture')
    if idea in LOCAL:rows=list(LOCAL[idea])
    else:
        from model_workflow.selected_portfolio import scenarios
        rows=[('primary' if i==0 else ('absent' if s['id']=='missing' else s['id']),s['label'],s['input'],s['purpose'])
              for i,s in enumerate(scenarios(idea))]
    return rows+[('missing','Aucune observation fournie',{},'Blocage attendu : collecter les preuves.')]

def scenario_keys(idea):
    try:return [r[0] for r in choices(idea)]
    except ValueError:return []

def fixture(idea,scenario='primary'):
    for key,_,data,_ in choices(idea):
        if key==scenario:return copy.deepcopy(data)
    raise ValueError('unknown_fixture')

class SnapshotOSV:
    def __init__(self):self.references=[]
    def query(self,ecosystem,name,version):
        for p in sorted((ROOT/'artifacts/seven-prototypes-20261013/osv-cache').glob('*.json')):
            row=json.loads(p.read_text(encoding='utf-8'))
            if row.get('query')=={'package':{'ecosystem':ecosystem,'name':name},'version':version}:
                digest=hashlib.sha256(json.dumps(row['response'],sort_keys=True).encode()).hexdigest()
                if digest!=row['sha256']:raise ValueError('snapshot_hash_mismatch')
                self.references.append({'file':p.name,'response_sha256':digest,'fetched_at_epoch':row['fetched_at_epoch']})
                return row['response']
        raise ValueError('historical_snapshot_unavailable')

def execute(idea,data,out):
    if idea not in IDEAS:raise ValueError('unknown_capability')
    if not data:return {'status':'needs_data','missing':['Required source observations'],'authorizes_execution':False}
    if idea in ('1.01','1.04'):
        from hybrid_analyzers.service import analyze
        r=analyze(idea,data,use_llm=False,out=out)
        if idea=='1.01':
            from delivery_agents.operations import classify
            r['classification_hypothesis']=classify({'decision_at':'2026-10-03T12:00:00Z','logs':[{'id':'FIXTURE-LOG','text':data['log'],'available_at':'2026-10-03T11:00:00Z'}]})
        return r
    if idea=='1.02':
        from pipeline_prototypes.portable_logistic import predict
        return predict(data)
    if idea in ('2.01','2.02','2.08','3.03','3.04','4.02'):
        from pipeline_prototypes.service import analyze
        osv=SnapshotOSV() if idea=='3.03' else None
        r=analyze(idea,data,out=out,osv_client=osv)
        if idea=='3.04' and 'authorization_known' in r.get('facts',{}):
            r['facts']['change_approval_known']=r['facts'].pop('authorization_known')
            r['adapter_field_mapping']={'source_field':'change approval indicator','destination_field':'change_approval_known','reason':'Existing broad credential-key guard; boolean meaning preserved'}
        if osv:r['historical_osv_snapshots']=osv.references;r['security_as_of']='historical snapshots only'
        return r
    from delivery_agents.operations import compute
    # Closed subset excludes all on-demand supervised fitting branches.
    assert idea in ('1.07','2.03','3.05','3.06','4.03','4.04','4.09')
    return compute(idea,data,audit_path=out/'events.jsonl')

def verify(idea,inputs,result):
    if not isinstance(result,dict) or result.get('authorizes_execution') is not False:return False
    if result.get('status') in ('error','needs_data'):return False
    if idea=='1.01':
        a=result.get('analysis',{});lines=inputs['log'].splitlines();s,e=a.get('start_line'),a.get('end_line')
        return type(s) is int and type(e) is int and 1<=s<=e<=len(lines) and a.get('excerpt')=='\n'.join(lines[s-1:e])
    validation=result.get('validation')
    if validation and any(validation.get(k) is not True for k in ('schema_ok','references_ok','numbers_ok')):return False
    return True

def partial(idea,result):
    if result.get('status')!='needs_data' or result.get('authorizes_execution') is not False:return False
    validation=result.get('validation',{})
    if not all(validation.get(k) is True for k in ('schema_ok','references_ok','numbers_ok')):return False
    field={'2.01':'policy','2.08':'policy_ranking','4.02':'deterministic_propagation'}.get(idea)
    if field:return result.get('facts',{}).get(field,{}).get('status')=='computed'
    return idea=='3.03' and bool(result.get('facts',{}).get('findings')) and bool(result.get('historical_osv_snapshots'))
