"""Read adapters: never refresh/sync a historical AnalysisRun or contact a model."""
import hashlib
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from console.identity import owner_for_user
from console.result_contract import result_error, engine_details, legacy_rows, explanation_refused
from workflow.services.pipelines import owned_pipeline
from workflow.services.portal import require_public_content, PortalInputError
from delivery.models import Artifact, AnalysisRun, encoded
from delivery.registry import SPECS
from delivery.services.dispatch import capabilities, assess
from delivery.services.provenance import inspect_evidence
from .registry import registry, TOOLS, MAX_OUTPUT

class ToolError(ValueError):
    """Static codes only; never propagate an input, credential or upstream error."""

def bounded(value):
    try:
        if len(encoded(value)) > MAX_OUTPUT: raise ToolError('tool_output_limit')
        require_public_content(value)
    except (PortalInputError, ValueError, TypeError, RecursionError):
        raise ToolError('sensitive_or_oversized_tool_output') from None
    return value

def scope(user, pipeline_id):
    run = owned_pipeline(user,pipeline_id)
    # Bound work BEFORE calling reusable evidence validators (which visit events).
    if (run.events.count()>32 or run.evidence.count()>128 or run.jobs.count()>64 or
        AnalysisRun.objects.filter(event__pipeline=run).count()>128):
        raise ToolError('pipeline_scope_limit')
    return run

def pipeline_view(user, pipeline_id):
    run=scope(user,pipeline_id)
    collection={}
    if run.mode=='OBSERVED_IMPORT' and run.manifest_snapshot.get('provider')=='github_actions':
        from ci_integration.diagnostics import collection_status
        collection=collection_status(run)
    return bounded({'pipeline':str(run.pk),'commit':run.commit.sha,'status':run.status,
        'collection':collection,
        'mode':run.mode,'failed_jobs':[{'id':str(j.pk),'job_key':j.job_key,'attempt':j.attempt,
            'status':j.status,'exit_code':j.exit_code} for j in run.jobs.filter(status__in=('FAILED','TIMED_OUT'))],
        'inconsistencies':(['successful_pipeline_has_failed_jobs'] if run.status=='SUCCEEDED' and
            run.jobs.filter(status__in=('FAILED','TIMED_OUT')).exists() else []),
        'authorizes_execution':False})

def capability_view(user,pipeline_id):
    scope(user,pipeline_id)
    rows=capabilities(user,pipeline_id)
    return bounded({'registry':registry(),'events':rows})

def artifact_view(user,pipeline_id,artifact_id, *, kind=None):
    run=scope(user,pipeline_id)
    item=get_object_or_404(Artifact,pk=artifact_id,pipeline=run)
    report=inspect_evidence(user,pipeline_id,item.pk)
    if not report['admissible'] or (kind and item.kind!=kind):
        raise ToolError('evidence_not_admissible')
    return bounded({'artifact_id':str(item.pk),'sha256':item.sha256,'origin':item.origin,
                    'payload':item.payload,'validation':report})

def analysis_view(user,pipeline_id,analysis_id):
    run=scope(user,pipeline_id)
    row=get_object_or_404(AnalysisRun.objects.select_related('event','backend_run'),pk=analysis_id,event__pipeline=run)
    base={'analysis_id':str(row.pk),'analyzer':row.analyzer,'analysis_status':row.status,
          'evidence_ids':list(row.evidence_ids),'usable':False,'engine':row.engine_observed}
    if row.backend_run_id:
        batch=row.backend_run
        if batch.owner!=owner_for_user(user): raise ToolError('backend_owner_mismatch')
        base['backend_run_id']=str(batch.pk)
        base['backend_state']=batch.state
        if row.status in ('QUEUED','RUNNING') and batch.state in ('completed','completed_with_errors','failed','cancelled'):
            base.update(inconsistency='analysis_backend_desynchronization',
                next_human_action='Request a separate, reviewed reconciliation of these two records; do not resubmit.',
                historical_result_present=bool(batch.results.get(row.analyzer)))
            return bounded(base)
    if row.status!='SUCCEEDED':
        base['reason']='analysis_not_successful'
        return bounded(base)
    inputs, ids, reasons, reports=assess(row.event,SPECS[row.analyzer])
    if reasons or not ids or set(ids)!=set(row.evidence_ids):
        base['reason']='current_evidence_not_admissible'
        return bounded(base)
    snapshot={k:v for k,v in row.input_snapshot.items() if k!='_evidence_report'}
    if inputs!=snapshot:
        base['reason']='analysis_input_evidence_mismatch'
        return bounded(base)
    p=row.result
    # Existing guard reused; stricter supervisor acceptance never promotes missing checks.
    if not isinstance(p,dict) or result_error(p,row.analyzer) or p.get('status') in ('needs_data','error'):
        base['reason']='backend_result_invalid'; return bounded(base)
    validation=p.get('validation',{})
    legacy=legacy_rows(p,row.analyzer)
    if legacy:
        v=legacy[0].get('verification',{})
        # A refused model wording leaves the specialist calculation usable; its text is never used.
        checked=all(v.get(k) is True for k in ('format_valid','reference_valid','decision_agreement')) or explanation_refused(legacy[0])
    else:
        checked=all(validation.get(k) is True for k in ('schema_ok','references_ok','numbers_ok')) and p.get('analyzer')==row.analyzer
    if not checked:
        base['reason']='explicit_backend_checks_missing';return bounded(base)
    def confirmed(value):
        if isinstance(value,dict):
            return any((k in ('confirmed','cause_confirmed') and v is True) or confirmed(v) for k,v in value.items())
        return isinstance(value,list) and any(confirmed(v) for v in value)
    if row.analyzer in ('1.04','2.02') and confirmed(p):
        base['reason']='unconfirmed_cause_required';return bounded(base)
    # Line extraction is independently checkable, beyond accepting a backend flag.
    if row.analyzer=='1.01':
        a=p.get('analysis',{}); log=inputs.get('log',''); lines=log.splitlines()
        start,end=a.get('start_line'),a.get('end_line');excerpt=a.get('excerpt')
        if (type(start) is not int or type(end) is not int or not 1<=start<=end<=len(lines) or
                not isinstance(excerpt,str) or not excerpt or excerpt!='\n'.join(lines[start-1:end])):
            base['reason']='excerpt_reference_invalid';return bounded(base)
    base.update(usable=True,result=p,result_sha256=hashlib.sha256(encoded(p)).hexdigest(),
                engine=engine_details(p,row.analyzer)['engine'],
                verification='Evidence context checked; semantic causality not established',
                evidence=[{'id':str(a.pk),'sha256':a.sha256,'origin':a.origin} for a in run.evidence.filter(pk__in=ids)],
                limitations=[SPECS[row.analyzer].limit])
    return bounded(base)

def read_tool(user,pipeline_id,name,arguments):
    if name not in TOOLS or name in ('request_authorized_analysis','summarize','validate_findings'):
        raise ToolError('tool_not_readable_or_unknown')
    if not isinstance(arguments,dict): raise ToolError('invalid_tool_arguments')
    if name=='inspect_pipeline' and not arguments: return pipeline_view(user,pipeline_id)
    if name=='list_capabilities' and not arguments: return capability_view(user,pipeline_id)
    if name in ('get_existing_analysis','inspect_analysis_result') and set(arguments)=={'analysis_id'}:
        return analysis_view(user,pipeline_id,arguments['analysis_id'])
    if name in ('inspect_evidence','get_job_logs','get_commit_diff','inspect_incident_history') and set(arguments)=={'artifact_id'}:
        if name=='inspect_evidence':
            scope(user,pipeline_id)
            return bounded(inspect_evidence(user,pipeline_id,arguments['artifact_id']))
        return artifact_view(user,pipeline_id,arguments['artifact_id'],kind={
            'get_job_logs':'JOB_LOG','get_commit_diff':'GIT_DIFF','inspect_incident_history':'INCIDENT_HISTORY'}[name])
    raise ToolError('invalid_tool_arguments')
