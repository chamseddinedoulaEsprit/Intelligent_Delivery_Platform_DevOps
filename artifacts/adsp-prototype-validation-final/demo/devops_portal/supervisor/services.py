"""Bounded coordination. GET is read-only; only explicit request_step may submit."""
from datetime import timedelta
import time
import uuid
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from console.authorization import AuthorizationUnavailable
from console.identity import require_user
from console.services import BackendError
from delivery.models import AnalysisRun
from delivery.registry import SPECS
from delivery.services import dispatch
from workflow.services.pipelines import owned_pipeline
from .models import Investigation, InvestigationStep, GOALS, TERMINAL
from .registry import MAX_STEPS, MAX_CALLS
from .tools import bounded, read_tool, ToolError, scope
from .evaluation import evaluate_investigation

PRIORITY = ('1.01','2.02','2.03','1.07','2.01','2.08')
WAITING = ('WAITING_APPROVAL','WAITING_RESULTS','REQUESTING')

def owned(user, pk):
    require_user(user)
    row=get_object_or_404(Investigation.objects.select_related('pipeline__repository__project','pipeline__commit'),pk=pk,requested_by=user)
    owned_pipeline(user,row.pipeline_id)
    return row

def remaining(inv):
    return max(0,(inv.deadline_at-timezone.now()).total_seconds())

def budget(inv, minimum=0):
    if inv.status in TERMINAL: raise ToolError('investigation_closed')
    if remaining(inv)<=minimum: raise ToolError('investigation_timeout')
    if inv.tool_calls>=MAX_CALLS: raise ToolError('investigation_call_limit')

def call(user,inv,name,args):
    budget(inv)
    inv.tool_calls+=1;inv.save(update_fields=['tool_calls','updated_at'])
    started=time.monotonic()
    output=read_tool(user,inv.pipeline_id,name,args)
    elapsed=max(0,int((time.monotonic()-started)*1000))
    if remaining(inv)<=0: raise ToolError('investigation_timeout')
    return output,elapsed

def record(inv,ordinal,objective,tool,dependencies,**kwargs):
    if ordinal>MAX_STEPS: raise ToolError('investigation_step_limit')
    return InvestigationStep.objects.create(investigation=inv,ordinal=ordinal,objective=objective,
                                           tool=tool,depends_on=dependencies,**kwargs)

def settle_read(user,inv,step):
    if step.status not in ('PENDING',*WAITING): return
    if step.depends_on and inv.steps.filter(ordinal__in=step.depends_on).exclude(status='SUCCEEDED').exists():
        step.status='SKIPPED';step.stop_reason='prerequisite_not_successful';step.save();return
    step.started_at=step.started_at or timezone.now()
    if not step.analysis_id:
        step.analysis=AnalysisRun.objects.filter(event_id=step.event_id,analyzer=step.analyzer).first()
    if step.analysis_id:
        output,ms=call(user,inv,'inspect_analysis_result',{'analysis_id':str(step.analysis_id)})
        step.result=output;step.duration_ms+=ms
        if output.get('inconsistency'):
            step.status='BLOCKED';step.stop_reason='manual_reconciliation_required'
        elif output.get('usable'):
            step.status='SUCCEEDED'
        elif output['analysis_status'] in ('QUEUED','RUNNING'):
            step.status='WAITING_RESULTS'
        elif output['analysis_status']=='READY' and not output.get('backend_run_id'):
            step.status='WAITING_APPROVAL'
        else:
            step.status='BLOCKED';step.stop_reason=output.get('reason','analysis_unavailable')
    else:
        step.status='WAITING_APPROVAL'
    if step.status not in WAITING: step.finished_at=timezone.now()
    step.save()

def summarize(inv):
    # No free-form model claims are promoted to observed facts.
    steps=list(inv.steps.all())
    first=next((s.result for s in steps if s.tool=='inspect_pipeline'),{})
    caps=next((s.result for s in steps if s.tool=='list_capabilities'),{})
    analyses=[s for s in steps if s.analyzer]
    evaluation=evaluate_investigation(inv,steps,first.get('collection',{}))
    accepted_ordinals={r['step'] for r in evaluation['agent_results'] if r['status']=='ACCEPTED'}
    accepted=[s for s in analyses if s.ordinal in accepted_ordinals]
    summary={
        'pipeline':str(inv.pipeline_id),'commit':inv.pipeline.commit.sha,
        'failed_jobs':first.get('failed_jobs',[]),'status':inv.status,
        'observed_facts':{'pipeline_status':first.get('status'),'mode':first.get('mode')},
        'collection':first.get('collection',{}),
        'evidence_matrix':evaluation['evidence_matrix'],
        'agent_results':evaluation['agent_results'],
        'evaluation_summary':evaluation['evaluation_summary'],
        'collection_gaps':evaluation['collection_gaps'],
        'investigation_conclusion':evaluation['investigation_conclusion'],
        'agents':sorted({s.agent_role for s in analyses}),
        'verified_results':[{'analysis_id':str(s.analysis_id),'analyzer':s.analyzer,'step':s.ordinal,
            'evidence_ids':s.result.get('evidence_ids',[]),'result_sha256':s.result.get('result_sha256'),
            'engine':s.result.get('engine')} for s in accepted],
        'relevant_logs':[], 'possible_root_causes':[], 'suspicious_components':[],
        'similar_incidents':[], 'recommended_remediations':[], 'policy_risk':[],
        'unavailable_capabilities':caps.get('unavailable',[]),
        'inconsistencies':list(caps.get('inconsistencies',[]))+[
            {'inconsistency':v} for v in first.get('inconsistencies',[])],
        'limitations':['Prototype consultatif. Aucune exécution de remédiation.',
            'Les contrôles de structure et de références ne confirment pas la causalité.',
            'Les résultats backend restent soumis à revue humaine ; moteurs non exécutés non vérifiés.'],
        'next_human_action':'Consulter les preuves et les limites avant toute décision.',
        'authorizes_execution':False,'status_label':'prototype',
    }
    mapping={'1.01':'relevant_logs','2.02':'possible_root_causes','2.03':'suspicious_components',
             '1.07':'similar_incidents','2.08':'recommended_remediations','2.01':'policy_risk'}
    for s in accepted:
        if s.analyzer in mapping:
            summary[mapping[s.analyzer]].append({'analysis_id':str(s.analysis_id),'step':s.ordinal,
                'evidence_ids':s.evidence_ids,'label':'Suggestion à vérifier' if s.analyzer=='1.01' else 'Hypothèse / proposition non confirmée'})
    for s in analyses:
        if s.result.get('inconsistency'):
            item={k:s.result[k] for k in ('analysis_id','backend_run_id','inconsistency')}
            if item not in summary['inconsistencies']: summary['inconsistencies'].append(item)
    if summary['inconsistencies']:
        summary['next_human_action']='Demander une réconciliation manuelle séparée ; aucune relance automatique.'
    elif any(s.status=='WAITING_APPROVAL' for s in analyses):
        summary['next_human_action']='Autoriser explicitement les analyses souhaitées avec votre session backend.'
    elif any(s.status in ('WAITING_RESULTS','REQUESTING') for s in analyses):
        summary['next_human_action']='Attendre le worker existant ; actualiser explicitement sans soumettre à nouveau.'
    elif not accepted:
        summary['next_human_action']='Collecter les preuves indiquées ; aucune cause établie.'
    if caps.get('deferred'): summary['limitations'].append('Capacités différées par le budget : '+str(caps['deferred']))
    if inv.summary.get('planning_advice'): summary['planning_advice']=inv.summary['planning_advice']
    # The normal refresh path must not discard the separately validated agentic trace.
    if inv.summary.get('agentic_orchestrator'):
        summary['agentic_orchestrator']=inv.summary['agentic_orchestrator']
    return bounded(summary)

def finish_state(inv):
    rows=list(inv.steps.exclude(analyzer=''))
    if any(s.status=='REQUESTING' for s in rows): inv.status='WAITING_RESULTS'
    elif any(s.status=='WAITING_APPROVAL' for s in rows): inv.status='WAITING_APPROVAL'
    elif any(s.status=='WAITING_RESULTS' for s in rows): inv.status='WAITING_RESULTS'
    else:
        pipeline_step=inv.steps.filter(tool='inspect_pipeline').first()
        collection=pipeline_step.result.get('collection',{}) if pipeline_step else {}
        review=evaluate_investigation(inv,list(inv.steps.all()),collection)
        good=review['evaluation_summary']['accepted']>0
        cap=inv.steps.filter(tool='list_capabilities').first()
        incomplete=bool(cap and (cap.result.get('unavailable') or cap.result.get('deferred') or cap.result.get('inconsistencies')))
        incomplete=incomplete or review['investigation_conclusion']=='PARTIAL'
        inv.status='PARTIAL' if good and incomplete else 'COMPLETED' if good else 'BLOCKED'
        inv.finished_at=timezone.now()
        inv.stop_reason='plan_exhausted' if good else 'no_verified_results'
        for s in inv.steps.filter(tool__in=('validate_findings','summarize')):
            s.status='SUCCEEDED';s.started_at=s.finished_at=timezone.now()
            s.result={'checked_analysis_steps':[r.ordinal for r in rows],
                'accepted_steps':[r['step'] for r in review['agent_results'] if r['status']=='ACCEPTED'],
                'policy':'Only validated results enter summary; failed and blocked dependencies remain limitations.'}
            s.save()
    inv.summary=summarize(inv);inv.save()

def stop(inv,code):
    inv.status='TIMED_OUT' if code=='investigation_timeout' else 'PARTIAL'
    inv.stop_reason=code;inv.finished_at=timezone.now()
    for s in inv.steps.filter(status__in=('PENDING',*WAITING)):
        s.status='SKIPPED';s.stop_reason=code;s.finished_at=timezone.now();s.save()
    inv.summary=summarize(inv);inv.save()
    return inv

def start(user,pipeline_id,request_key,goal='failed_pipeline'):
    run=scope(user,pipeline_id)
    if goal not in GOALS: raise ValidationError('unknown_investigation_goal')
    try: key=uuid.UUID(str(request_key))
    except (ValueError,TypeError,AttributeError): raise ValidationError('invalid_request_key') from None
    old=Investigation.objects.filter(request_key=key).first()
    if old:
        old=owned(user,old.pk)
        if old.pipeline_id!=run.pk or old.goal!=goal: raise ValidationError('request_key_conflict')
        return old
    if run.repository.project.archived: raise ValidationError('project_archived')
    with transaction.atomic():
        # Serializes creation on databases supporting row locks. Unique UUID is also enforced by SQL.
        type(run).objects.select_for_update().get(pk=run.pk)
        now=timezone.now()
        inv=Investigation.objects.create(pipeline=run,requested_by=user,request_key=key,goal=goal,
            started_at=now,deadline_at=now+timedelta(seconds=120))
        try:
            facts,ms=call(user,inv,'inspect_pipeline',{})
            record(inv,1,'Inspecter le pipeline et les jobs','inspect_pipeline',[],status='SUCCEEDED',result=facts,
                started_at=now,finished_at=timezone.now(),duration_ms=ms)
            caps,ms=call(user,inv,'list_capabilities',{})
            targets=PRIORITY if goal=='failed_pipeline' else tuple(k for k,s in SPECS.items() if s.objective==goal)
            relevant=[r for r in caps['events'] if r['analyzer'] in targets]
            unavailable=[{'analyzer':r['analyzer'],'event_id':r['event_id'],'reasons':r['reasons']} for r in relevant if not r['admissible']]
            for k in targets:
                if not any(r['analyzer']==k for r in relevant): unavailable.append({'analyzer':k,'reasons':[{'code':'EVENT_ABSENT','message':'Événement et preuves requis absents.'}]})
            inconsistent=[]
            for a in AnalysisRun.objects.filter(event__pipeline=run,status__in=('QUEUED','RUNNING'),backend_run__state__in=('completed','completed_with_errors','failed','cancelled')).select_related('backend_run'):
                inconsistent.append({'analysis_id':str(a.pk),'backend_run_id':str(a.backend_run_id),'inconsistency':'analysis_backend_desynchronization'})
            selected=sorted([r for r in relevant if r['admissible']],key=lambda r:(targets.index(r['analyzer']),r['event_id']))
            cap_result={'unavailable':unavailable,'inconsistencies':inconsistent,
                'deferred':max(0,len(selected)-6),'registered_analyzers':[r['analyzer_id'] for r in caps['registry']],
                'availability':'Evidence admissibility only; engines unverified until authorized execution.'}
            record(inv,2,'Vérifier les preuves et les capacités','list_capabilities',[1],status='SUCCEEDED',
                result=bounded(cap_result),started_at=now,finished_at=timezone.now(),duration_ms=ms)
            for ordinal,item in enumerate(selected[:6],3):
                spec=SPECS[item['analyzer']]
                step=record(inv,ordinal,'Examiner '+spec.identifier,'inspect_analysis_result',[2],
                    analyzer=spec.identifier,event_id=item['event_id'],agent_role=spec.objective,evidence_ids=item['evidence_ids'])
                settle_read(user,inv,step)
            n=inv.steps.count()
            # Join barriers accept settled failures as explicit partial findings, never as success prerequisites for an analyzer.
            record(inv,n+1,'Vérifier les résultats disponibles','validate_findings',list(range(3,n+1)))
            record(inv,n+2,'Produire une synthèse consultative','summarize',[n+1])
            finish_state(inv)
        except ToolError as exc:
            stop(inv,str(exc))
        return inv

def still_computing(step):
    """True while the backend is still computing this step's analysis: reading it again changes nothing
    and would only spend one of the investigation's tool calls."""
    if step.status!='WAITING_RESULTS' or not step.analysis_id: return False
    analysis=AnalysisRun.objects.filter(pk=step.analysis_id).select_related('backend_run').first()
    if analysis is None or analysis.status not in ('QUEUED','RUNNING'): return False
    return not analysis.backend_run_id or analysis.backend_run.state in ('queued','authorization_pending','running')

def advance(user,pk):
    owned(user,pk)
    with transaction.atomic():
        inv=Investigation.objects.select_for_update().get(pk=pk)
        if inv.status in TERMINAL: return inv
        try:
            budget(inv)
            for step in inv.steps.exclude(analyzer='').filter(status__in=('WAITING_RESULTS','REQUESTING')):
                if step.status=='REQUESTING':
                    # A process may have died after reservation. Never retry the submission.
                    step.status='BLOCKED';step.stop_reason='submission_outcome_uncertain';step.save()
                    continue
                if still_computing(step): continue   # not arrived yet: no tool call spent
                settle_read(user,inv,step)
            finish_state(inv)
        except ToolError as exc: stop(inv,str(exc))
        return inv

def request_step(user,session,pk,step_id,*,stop_on_transient=True):
    # stop_on_transient=False is used by the agentic orchestrator only: a backend that was unreachable
    # during the preflight GET leaves the step BLOCKED (no job created) instead of closing the investigation.
    owned(user,pk)
    # Durable one-shot claim BEFORE external preflight. A crash requires human reconciliation.
    with transaction.atomic():
        inv=Investigation.objects.select_for_update().get(pk=pk)
        step=get_object_or_404(inv.steps,pk=step_id)
        if inv.status in TERMINAL or step.status!='WAITING_APPROVAL': return inv
        if inv.pipeline.repository.project.archived: raise ValidationError('project_archived')
        try: budget(inv,minimum=35)  # Existing catalog GET has (3,30)s timeout; never wait for a backend job.
        except ToolError as exc: return stop(inv,str(exc))
        if inv.steps.filter(ordinal__in=step.depends_on).exclude(status='SUCCEEDED').exists():
            raise ValidationError('prerequisite_not_successful')
        inv.tool_calls+=1;inv.save(update_fields=['tool_calls','updated_at'])
        step.status='REQUESTING';step.request_started_at=timezone.now();step.save()
    began=time.monotonic();outcome='';row=None
    try:
        # This is the ONLY writing tool. Existing reservation and exact session binding are reused.
        if not step.analysis_id:
            dispatch.refresh_plan(user,inv.pipeline_id)
            step.analysis=AnalysisRun.objects.get(event_id=step.event_id,analyzer=step.analyzer)
        current=AnalysisRun.objects.get(pk=step.analysis_id)
        if current.backend_run_id:
            outcome='already_requested_check_existing'
            row=current
        else:
            row=dispatch.submit_analysis(user,session,step.analysis_id)
            outcome='requested' if row.backend_run_id else 'submission_not_confirmed'
    except AuthorizationUnavailable:
        outcome='authorization_missing_expired_or_revoked'
    except BackendError as exc:
        outcome='backend_refused' if exc.status_code in (401,403) else 'backend_unavailable_or_uncertain'
    except (ValidationError,ValueError,TypeError):
        outcome='evidence_or_authorization_refused'
    except Exception:
        outcome='submission_outcome_uncertain'  # Never log upstream text or retry.
    with transaction.atomic():
        inv=Investigation.objects.select_for_update().get(pk=pk)
        step=inv.steps.get(pk=step_id)
        step.duration_ms+=max(0,int((time.monotonic()-began)*1000))
        if row:
            step.analysis=row;step.evidence_ids=row.evidence_ids
        step.result={'request_outcome':outcome,'analysis_id':str(step.analysis_id) if step.analysis_id else None,
                     'authorizes_execution':False}
        step.status='WAITING_RESULTS' if outcome in ('requested','already_requested_check_existing') else 'BLOCKED'
        step.error_code='' if step.status=='WAITING_RESULTS' else outcome
        step.save()
        if inv.status in TERMINAL:
            step.status='SKIPPED';step.stop_reason='investigation_closed_submission_may_exist';step.save()
            inv.summary=summarize(inv);inv.save();return inv
        if remaining(inv)<=0: return stop(inv,'investigation_timeout')
        fatal=('authorization_missing_expired_or_revoked','backend_refused','submission_outcome_uncertain')
        if outcome in fatal or (stop_on_transient and outcome=='backend_unavailable_or_uncertain'):
            return stop(inv,outcome)
        finish_state(inv)
        return inv

def cancel(user,pk):
    owned(user,pk)
    with transaction.atomic():
        inv=Investigation.objects.select_for_update().get(pk=pk)
        if inv.status in TERMINAL: return inv
        stop(inv,'cancelled_by_user_no_backend_job_cancelled')
        inv.status='CANCELLED';inv.summary=summarize(inv);inv.save()
        return inv
