"""Strict versioned contracts around the preserved specialist prototypes."""
import copy
import json
from jsonschema import Draft202012Validator
from delivery_agents.catalog import SPECS
from delivery_agents.operations import FEATURES
from delivery_agents.validation import instant, canonical

VERSION='contracts-v1'
STRING={'type':'string','minLength':1,'maxLength':12000}
ID={'type':'string','minLength':1,'maxLength':160,'pattern':r'^[A-Za-z0-9_.:/@+-]+$'}
NUM={'type':'number','minimum':0,'maximum':1e9}
BOOL={'type':'boolean'}
DATE={**STRING,'maxLength':40}
ANY={'type':['object','array','string','number','boolean','null']}

def obj(props,required=()):
    return {'type':'object','properties':props,'required':list(required),'additionalProperties':False}

def array(item,maximum=10000):return {'type':'array','items':item,'maxItems':maximum}
def enum(*values):return {'type':'string','enum':list(values)}
def mapping(item):return {'type':'object','additionalProperties':item,'maxProperties':1000}
def record(props,required=()):
    return obj({'id':ID,'available_at':DATE,'observed_at':DATE,'run_id':ID,'artifact_id':ID,
                'commit_id':ID,'attempt_id':ID,'module_id':ID,**props},required)

ACTION=obj({'id':ID,'kind':ID,'environment':ID,'parameters':mapping(ANY),
    'destructive':BOOL,'reversible':BOOL,'evidence_ids':array(ID,100),
    'estimated_cost':NUM,'approval':obj({'action_digest':ID,'reviewer':ID,'issued_at':DATE,'expires_at':DATE})})
POLICY=obj({'allowed_kinds':array(ID,100),'allowed_environments':array(ID,100),
    'allowed_parameters':mapping(mapping(array(ANY,100))), 'approval_environments':array(ID,100),
    'blocked_severities':array(enum('LOW','MEDIUM','HIGH','CRITICAL','UNKNOWN'),5),
    'max_database_age_hours':NUM})
NODE=obj({'duration_min':NUM,'state':enum('pending','running','completed','failed','blocked'),
          'owner':{'type':['string','null'],'maxLength':160},'elapsed_min':NUM,'cached_input_valid':BOOL})
EDGE={'oneOf':[{**array(ID,2),'minItems':2},obj({'from':ID,'to':ID,'kind':enum('hard','soft','unknown')},('from','to','kind'))]}
GRAPH=obj({'source':ID,'nodes':mapping({'oneOf':[NUM,NODE]}),'edges':array(EDGE,1000)},('nodes','edges'))
TARGET=obj({'environment':ID,'artifact':ID,'procedure':ID},('environment','artifact','procedure'))
CHECK=obj({'passed':{'type':['boolean','null']},'evidence_id':ID,'target_context':TARGET,
           'observed_at':DATE,'available_at':DATE,'valid_until':DATE})
FEATURE_SCHEMAS={}
for aid,names in FEATURES.items():
    fields={n:copy.deepcopy(NUM) for n in names}
    for n in names:
        if 'rate' in n:fields[n]['maximum']=1
        if 'coverage_pct' in n:fields[n]['maximum']=100
        if n=='complexity_delta':fields[n]['minimum']=-1e6
    FEATURE_SCHEMAS[aid]=obj(fields,names)

PROPERTIES={
 'logs':array(record({'text':STRING,'stage':ID,'result':enum('passed','failed','unknown')},('id','text','available_at'))),
'incidents':array(record({'started_at':DATE,'restored_at':{'anyOf':[DATE,{'type':'null'}]}},('id','started_at','available_at'))),
 'incident_age_min':NUM,
 'test_attempts':array(record({'test_id':ID,'environment_id':ID,'seed':{'type':['number','string','null']},
     'order_id':ID,'outcome':enum('pass','fail','skipped','unknown')},('test_id','commit_id','environment_id','outcome','available_at'))),
 'documents':array(record({'text':STRING,'resolution':STRING,'resolution_available_at':DATE},('id','text','available_at'))),
 'query_text':STRING,'incident_id':ID,
 'commits':array(record({'files':array(STRING,1000)},('id','files','available_at'))),'symptom_files':array(STRING,1000),
 'action':ACTION,'policy':POLICY,
 'checks':obj({n:{'type':['boolean','null']} for n in ('preconditions','backup','restoration_test','scope_verified')}),
 'observations':array(record({'statement':STRING,'content':ANY,'contradicts':array(ID,100)},('id','observed_at','available_at'))),
 'hypotheses':array(STRING,100),
 'components':array(obj({'location':STRING,'signatures':array(STRING,100),
     'contradiction_signatures':array(STRING,100)},('location','signatures')),200),
 'candidates':array(ACTION,100),
 'state':{'type':'object'},'changes':array(obj({'path':STRING,'value':ANY},('path','value')),100),
 'assertions':array(obj({'path':STRING,'equals':ANY},('path','equals')),100),
 'feedback':array(record({'recommendation_id':ID,'context':ID,'action_kind':ID,'accepted':BOOL,
     'restored':{'type':['boolean','null']},'outcome_available_at':DATE,'reason':STRING,'version':ID},('context','action_kind','accepted','available_at'))),
 'event':{'type':'object','properties':{'id':ID},'required':['id'],'maxProperties':100},
 'scan':obj({'complete':BOOL,'scanner':ID,'version':ID,'artifact':ID,'available_at':DATE,'database_as_of':DATE,
     'findings':array(obj({'id':ID,'severity':enum('LOW','MEDIUM','HIGH','CRITICAL','UNKNOWN'),
     'package':STRING,'installed_version':STRING,'fixed_version':STRING,'resource':STRING,'source_ref':STRING},('id','severity')),10000)}),
 'expected_config':ANY,'observed_config':ANY,'reference_version':ID,
 'approved_paths':array(STRING,1000),'ignored_paths':array(STRING,1000),
 'iac_resources':array(obj({'id':ID,'type':ID,'properties':{'type':'object'}},('id','type','properties')),1000),
 'target_context':TARGET,'rollback_checks':obj({n:CHECK for n in ('artifact','procedure_test','schema_compatibility','dependencies','permissions','health_criteria')}),
 'commit_id':ID,'coverage_commit_id':ID,'changed_lines':mapping(array({'type':'integer','minimum':1},100000)),
 'covered_lines':mapping(array({'type':'integer','minimum':1},100000)),
 'pipeline_graph':GRAPH,
 'duration_history':array(record({'node':ID,'duration_min':NUM,'finished_at':DATE,'context':ID},('node','duration_min','finished_at','available_at','context'))),
 'deadline':DATE,'context':ID,'observed_value':NUM,'minimum_delta':NUM,
 'persistence_count':{'type':'integer','minimum':1,'maximum':100},'episode_id':ID,
 'recent_values':array(record({'value':NUM,'context':ID},('value','context','available_at')),100),
 'runs':array(record({'pipeline_type':ID,'status':enum('success','failed','cancelled','running','unknown'),
     'duration_min':NUM,'finished_at':DATE},('id','pipeline_type','status','available_at'))),
 'period_start':DATE,'period_end':DATE,'phase':ID,'group_id':ID,
 'runtime_trial_id':ID,
}
OPTIONAL={
 '1.01':('phase',),'1.03':('incident_age_min',),'1.07':('incident_id',),'1.08':('incident_id',),
 '2.02':('hypotheses',),'3.04':('approved_paths','ignored_paths'),
 '2.07':('runtime_trial_id',),
 '4.01':('context',),'4.05':('context',),'4.03':('minimum_delta','recent_values','persistence_count','episode_id'),
}
COMMON={'decision_at':DATE,'_fixture':BOOL,'provenance':STRING,'group_id':ID,
        'source_context':obj({'run_id':ID,'attempt_id':ID,'commit_id':ID,'module_id':ID,'artifact_id':ID,'environment_id':ID}),
        'artifact_refs':array(obj({'id':ID,'kind':ID,'version':ID,'available_at':DATE,
         'sha256':{'type':'string','pattern':'^[a-f0-9]{64}$'},'verification':enum('unverified','lab_observed','human_reviewed')},('id','kind','version','available_at','verification')),100),
        'model_version':ID}

class ContractError(ValueError):pass

def input_schema(aid):
    spec=SPECS[aid];props=copy.deepcopy(COMMON)
    for k in (*spec.required,*OPTIONAL.get(aid,())):
        if k=='features':props[k]=FEATURE_SCHEMAS[aid]
        elif k=='history':
            if aid in FEATURES:
                props[k]=array(record({'group_id':ID,'decision_at':DATE,'features_available_at':DATE,'label_available_at':DATE,
                    'features':FEATURE_SCHEMAS[aid],'label':{'type':'integer','enum':[0,1]}},
                    ('id','group_id','decision_at','features_available_at','label_available_at','features','label','available_at')))
            else:props[k]=array(record({'value':NUM,'context':ID},('value','context','available_at')))
        else:props[k]=copy.deepcopy(PROPERTIES[k])
    # Missing fields are handled as needs_data, not a format exception.
    return obj(props)

DATE_NAMES={'decision_at','available_at','observed_at','started_at','restored_at','finished_at','deadline',
            'period_start','period_end','features_available_at','label_available_at','resolution_available_at',
            'outcome_available_at','database_as_of','valid_until','issued_at','expires_at'}

def validate_input(aid,p):
    if aid not in SPECS:raise ContractError('Unknown idea ID')
    if not isinstance(p,dict):raise ContractError('Input must be an object')
    try:canonical(p)
    except (ValueError,TypeError) as exc:raise ContractError('JSON contains a non-finite or non-JSON value') from exc
    clean=copy.deepcopy(p)
    required=('decision_at',*SPECS[aid].required)
    unknown=[k for k in required if k in clean and clean[k] is None]
    for k in unknown:del clean[k]
    errors=sorted(Draft202012Validator(input_schema(aid)).iter_errors(clean),key=lambda e:str(list(e.path)))
    if errors:raise ContractError('; '.join(f'{list(e.path)}: {e.message}' for e in errors[:8]))
    def dates(node):
        if isinstance(node,dict):
            for k,v in node.items():
                if k in DATE_NAMES and v is not None:
                    try:node[k]=instant(v).isoformat()
                    except (ValueError,TypeError) as exc:raise ContractError(f'Invalid zoned timestamp: {k}') from exc
                elif k not in ('expected_config','observed_config','state','parameters','event','value','equals','content','properties'):
                    dates(v)
        elif isinstance(node,list):
            for v in node:dates(v)
    dates(clean)
    if aid=='1.03':
        for row in clean.get('incidents',[]):
            if row.get('restored_at') and not instant(row['started_at'])<=instant(row['restored_at'])<=instant(row['available_at']):
                raise ContractError('Incident restoration must occur before the snapshot availability')
    context=clean.get('source_context',{})
    for rowskey in ('logs','observations','test_attempts'):
        for row in clean.get(rowskey,[]):
            for k in ('run_id','artifact_id','commit_id','attempt_id'):
                if row.get(k) and context.get(k) and row[k]!=context[k]:raise ContractError(f'Inconsistent {k} in {rowskey}')
    if clean.get('decision_at'):
        now=instant(clean['decision_at'])
        for ref in clean.get('artifact_refs',[]):
            if instant(ref['available_at'])>now:raise ContractError('Artifact reference unavailable at decision')
    return clean,{'version':VERSION,'missing':[k for k in required if k not in clean],
                  'unknown_fields':unknown,'source_identity_complete':all(context.get(k) for k in ('run_id','attempt_id','commit_id','artifact_id')),
                  'source_verified':False}

OUTPUT=obj({'status':enum('computed','needs_data'),'decision':STRING,'data':{'type':'object'},
    'limitations':array(STRING,100),'required':array(STRING,100),'authorizes_execution':{'const':False}},
    ('status','decision','data','limitations','required','authorizes_execution'))

DECISIONS={
 '1.01':'configuration dependency infrastructure tests code unknown', '1.02':'scored','1.03':'estimated unresolved_tail',
 '1.04':'suspected_flaky insufficient_controls no_mixed_outcomes','1.07':'retrieved','1.08':'recommendations','1.09':'candidates',
 '2.01':'high unknown bounded','2.02':'evidence_dossier','2.03':'localized unknown',
 '2.04':'denied approval_required approved_for_review eligible_for_review','2.06':'scored','2.07':'simulation_passed simulation_failed',
 '2.08':'ranked no_admissible_action','2.09':'denied approval_required approved_for_review eligible_for_review',
 '2.11':'preferences_learned','2.14':'audited','3.01':'scored','3.02':'scored','3.03':'blocked unknown no_policy_violation',
 '3.04':'differences','3.05':'misconfiguration unknown no_scoped_violation','3.06':'unknown coverage_gaps covered',
 '3.12':'not_ready unknown ready_for_human_review','4.01':'forecast','4.02':'propagated',
 '4.03':'anomaly_signal within_baseline transient_deviation duplicate_episode','4.04':'descriptive','4.05':'sla_estimate',
 '4.09':'critical_path','4.10':'impact_mapped'}

DATA_FIELDS={
 '1.01':'matches:object excluded:array phase:string',
 '1.03':'remaining_median_min:nullable_number at_risk_at_age:integer censored:integer events:integer survival_curve:array excluded:array',
 '1.04':'suspects:array incomplete_attempts:integer excluded:array',
 '1.07':'matches:array','1.08':'matches:array','1.09':'ranked:array next_reproduction:nullable_string excluded:array',
 '2.01':'risk_tier:string checks:object evidence_completeness:fraction success_probability:null',
 '2.02':'facts:array excluded:array hypotheses:array contradictions:array confirmed_cause:null',
 '2.03':'ranked_locations:array excluded:array','2.04':'reasons:array','2.09':'reasons:array',
 '2.07':'before_digest:string after_digest:string simulated_state:object checks:array scope:string runtime_trial:object',
 '2.08':'ranked:array rejected:array','2.11':'contextual_preferences:array excluded:array',
 '2.14':'entry:object duplicate:boolean integrity_verified:boolean',
 '3.03':'blocked:array unknown:array artifact:string scanner:string',
 '3.04':'diff:array reference_version:string path_convention:string','3.05':'findings:array unsupported_or_missing:array',
 '3.06':'uncovered_changed_lines:object missing_coverage_files:array','3.12':'checks:object',
 '4.01':'remaining_p50_min:number remaining_p90_min:number samples:integer excluded:array',
 '4.02':'potentially_affected:array blocked_by_hard_dependencies:array unknown_edges:array owners:object observed_unhealthy:array',
 '4.03':'median:number MAD:number threshold:number value:number eligible_count:integer excluded:array persistence_count:integer persistence_satisfied:boolean recent_excluded:array deduplicated:boolean',
 '4.04':'cohorts:object excluded:array other_counts:object',
 '4.05':'remaining_p50_min:number remaining_p90_min:number samples:integer excluded:array estimated_breach_fraction:fraction',
 '4.09':'duration_min:number path:array slack_min:object',
 '4.10':'potentially_affected:array blocked_by_hard_dependencies:array unknown_edges:array owners:object observed_unhealthy:array'}
for _aid in FEATURES:
    DATA_FIELDS[_aid]='class_score:fraction score_type:string model_version:string model_scope:string training_as_of:string production_approved:boolean'

def data_schema(aid):
    types={'number':NUM,'integer':{'type':'integer','minimum':0},'fraction':{'type':'number','minimum':0,'maximum':1},
        'string':STRING,'nullable_string':{'type':['string','null']},'nullable_number':{'anyOf':[NUM,{'type':'null'}]},
        'null':{'type':'null'},'array':array(ANY,100000),'object':{'type':'object'},'boolean':BOOL}
    props={key:copy.deepcopy(types[kind]) for key,kind in (part.split(':') for part in DATA_FIELDS[aid].split())}
    props['unknown_fields']=array(STRING,100)
    return obj(props)

def output_schema(aid):
    schema=copy.deepcopy(OUTPUT)
    schema['properties']['decision']={'enum':['needs_data',*DECISIONS[aid].split()]}
    schema['properties']['data']=data_schema(aid)
    required=[part.split(':')[0] for part in DATA_FIELDS[aid].split() if part.split(':')[0] not in ('runtime_trial','deduplicated')]
    schema['allOf']=[{'if':{'properties':{'status':{'const':'computed'}}},'then':{'properties':{'data':{'required':required}}}}]
    return schema

def validate_output(result,aid=None):
    # Normalize Python tuples to their actual JSON array transport representation.
    result=json.loads(canonical(result))
    Draft202012Validator(output_schema(aid) if aid else OUTPUT).validate(result)
    if (result['decision']=='needs_data') != (result['status']=='needs_data'):
        raise ContractError('Output status and missing-data decision disagree')
    canonical(result)
    return result
