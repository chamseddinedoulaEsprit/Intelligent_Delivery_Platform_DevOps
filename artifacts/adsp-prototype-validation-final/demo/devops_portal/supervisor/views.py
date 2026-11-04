import uuid
from django import forms
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.debug import sensitive_post_parameters
from workflow.views import django_identity
from workflow.services.pipelines import owned_pipeline
from delivery.views import notice
from delivery.ui import investigation_snapshot, response as ui_response, label, TRACE_LABELS, ROLE_LABELS
from .models import GOALS, TERMINAL
from .services import owned, start, advance, request_step, cancel, remaining
from .tools import ToolError
from .advisor import advise
from .orchestrator import (run_agentic, continue_agentic, authorize_pending, sync_pipeline_results,
                           results_arrived, work_available)

class StartForm(forms.Form):
    request_key=forms.UUIDField(widget=forms.HiddenInput)
    goal=forms.ChoiceField(choices=[(k,v) for k,v in zip(GOALS,(
        'Comprendre cet échec de pipeline','Aider le développeur','Investiguer un incident',
        'Vérifier la sécurité','Comprendre les livraisons'))])

class AgentForm(forms.Form):
    request_key=forms.UUIDField(widget=forms.HiddenInput)
    request_text=forms.CharField(max_length=2000,widget=forms.Textarea(attrs={'rows':4}),label='Votre demande')

def _agent_permission(user):
    return user.has_perm('prototype_lab.run_fixture')

@django_identity
@require_GET
def agent(request,pipeline_id):
    run=owned_pipeline(request.user,pipeline_id)
    if not _agent_permission(request.user):
        return notice(request,'Permission de démonstration requise pour lancer l’orchestrateur.')
    return render(request,'supervisor/agent.html',{'run':run,
        'form':AgentForm(initial={'request_key':uuid.uuid4()}),
        'history':run.investigations.filter(requested_by=request.user,
            summary__has_key='agentic_orchestrator').order_by('-created_at')[:10]})

@sensitive_post_parameters('request_text')
@django_identity
@require_POST
def agent_run(request,pipeline_id):
    owned_pipeline(request.user,pipeline_id)
    if not _agent_permission(request.user):
        return notice(request,'Permission de démonstration requise pour lancer l’orchestrateur.')
    form=AgentForm(request.POST)
    if not form.is_valid():
        return notice(request,'Demande agentique invalide ou trop longue.')
    try:
        inv=run_agentic(request.user,request.session,pipeline_id,
            form.cleaned_data['request_text'],form.cleaned_data['request_key'])
    except (ValidationError,ToolError):
        return notice(request,'Orchestration refusée : périmètre, preuve, modèle ou budget à vérifier.')
    return redirect('supervisor:agent_status',pk=inv.pk)

@django_identity
@require_GET
def agent_status(request,pk):
    inv=owned(request.user,pk)
    if not inv.summary.get('agentic_orchestrator'):
        return notice(request,'Cette investigation ne contient pas de trace agentique.')
    agentic=inv.summary['agentic_orchestrator']
    awaiting=_awaiting_authorization(inv,agentic)
    display_steps=[]
    for step in inv.steps.exclude(analyzer=''):
        review=agentic.get('reviews',{}).get(str(step.pk),{})
        display_steps.append({'step':step,'label':label(step.status),
            'role':ROLE_LABELS.get(step.agent_role,'Analyse'),
            'explanation':(review.get('specialist',{}).get('detail','')
                if review.get('response_evaluator',{}).get('deterministic_accepted') else ''),
            'external':review.get('external_review'),
            'corrected':bool(review.get('specialist',{}).get('corrected_by'))})
    display_trace=[{**item,'label':TRACE_LABELS.get(item.get('type'),'Décision')} for item in agentic.get('trace',[])]
    return render(request,'supervisor/agent_status.html',{'investigation':inv,
        'agentic':agentic,'steps':inv.steps.exclude(analyzer=''),'awaiting_authorization':awaiting,
        'backend_connected':bool(request.session.get('backend_authorization')),
        'closed':bool(agentic.get('finished')) or inv.status in ('TIMED_OUT','CANCELLED'),
        'display_steps':display_steps,'display_trace':display_trace,
        # WAITING_APPROVAL is also the technical state of a reopened loop; "Autorisation requise" is shown
        # only when a step really waits for the human authorization.
        'status_label':'Terminé' if agentic.get('finished') else
            label('RUNNING') if inv.status=='WAITING_APPROVAL' and not awaiting else label(inv.status),
        'live_snapshot':investigation_snapshot(inv, results_arrived(inv), work_available(inv))})

@django_identity
@require_GET
def agent_status_json(request,pk):
    inv=owned(request.user,pk)
    return ui_response(investigation_snapshot(inv, results_arrived(inv), work_available(inv)))

def _awaiting_authorization(inv,agentic):
    # A plan prepared without a session (automatic trigger) waits for an explicit human authorization.
    return inv.steps.exclude(analyzer='').filter(status='WAITING_APPROVAL').exists() and not agentic.get('finished')

@sensitive_post_parameters()
@django_identity
@require_POST
def agent_authorize(request,pk):
    inv=owned(request.user,pk)
    if not inv.summary.get('agentic_orchestrator'):
        return notice(request,'Cette investigation ne contient pas de trace agentique.')
    if not _agent_permission(request.user):
        return notice(request,'Permission de démonstration requise pour lancer l’orchestrateur.')
    try:
        authorize_pending(request.user,request.session,pk)
    except (ValidationError,ToolError):
        return notice(request,'Autorisation refusée : session backend, preuve ou budget à vérifier.')
    return redirect('supervisor:agent_status',pk=pk)

@sensitive_post_parameters()
@django_identity
@require_POST
def agent_refresh(request,pk):
    # One loop turn: settle backend results, review one result, maybe delegate a suggested step.
    inv=owned(request.user,pk)
    agentic=inv.summary.get('agentic_orchestrator')
    if not agentic:
        return notice(request,'Cette investigation ne contient pas de trace agentique.')
    if _awaiting_authorization(inv,agentic) and not agentic.get('authorized_at'):
        # Nothing runs before the human authorization; do not consume the time budget.
        return redirect('supervisor:agent_status',pk=pk)
    sync_pipeline_results(inv.pipeline_id)  # results already stored by the worker; no backend call
    if results_arrived(inv):
        advance(request.user,pk)  # read results only when one arrived: waiting costs no tool call
    try:
        continue_agentic(request.user,request.session,pk)
    except (ValidationError,ToolError):
        return notice(request,'Orchestration interrompue : budget, preuve ou autorisation à vérifier.')
    return redirect('supervisor:agent_status',pk=pk)

@django_identity
@require_GET
def prepare(request,pipeline_id):
    run=owned_pipeline(request.user,pipeline_id)
    return render(request,'supervisor/start.html',{'run':run,'form':StartForm(initial={'request_key':uuid.uuid4(),'goal':'failed_pipeline'}),
        'history':run.investigations.filter(requested_by=request.user).order_by('-created_at')[:20]})

@sensitive_post_parameters()
@django_identity
@require_POST
def create(request,pipeline_id):
    owned_pipeline(request.user,pipeline_id)
    form=StartForm(request.POST)
    if not form.is_valid(): return notice(request,'Objectif ou identifiant de demande invalide.')
    try: inv=start(request.user,pipeline_id,**form.cleaned_data)
    except (ValidationError,ToolError): return notice(request,'Investigation refusée : périmètre, budget ou preuves à vérifier.')
    return redirect('supervisor:detail',pk=inv.pk)

@django_identity
@require_GET
def detail(request,pk):
    inv=owned(request.user,pk)
    return render(request,'supervisor/detail.html',{'investigation':inv,'steps':inv.steps.all(),
        'expired':remaining(inv)<=0,'closed':inv.status in TERMINAL})

@sensitive_post_parameters()
@django_identity
@require_POST
def submit(request,pk,step_id):
    try: request_step(request.user,request.session,pk,step_id)
    except (ValidationError,ToolError): return notice(request,'Demande refusée : prérequis, autorisation ou budget à vérifier.')
    return redirect('supervisor:detail',pk=pk)

@django_identity
@require_POST
def refresh(request,pk):
    advance(request.user,pk)
    return redirect('supervisor:detail',pk=pk)

@django_identity
@require_POST
def stop(request,pk):
    cancel(request.user,pk)
    return redirect('supervisor:detail',pk=pk)

@sensitive_post_parameters()
@django_identity
@require_POST
def advice(request,pk):
    advise(request.user,request.session,pk)
    return redirect('supervisor:detail',pk=pk)
