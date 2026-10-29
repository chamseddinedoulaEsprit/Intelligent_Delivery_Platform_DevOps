import uuid
from django import forms
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.debug import sensitive_post_parameters
from workflow.views import django_identity
from workflow.services.pipelines import owned_pipeline
from delivery.views import notice
from .models import GOALS, TERMINAL
from .services import owned, start, advance, request_step, cancel, remaining
from .tools import ToolError
from .advisor import advise
from .orchestrator import run_agentic, review_completed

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
    return render(request,'supervisor/agent_status.html',{'investigation':inv,
        'agentic':inv.summary['agentic_orchestrator'],'steps':inv.steps.exclude(analyzer=''),
        'closed':inv.status in TERMINAL})

@django_identity
@require_POST
def agent_refresh(request,pk):
    inv=owned(request.user,pk)
    if not inv.summary.get('agentic_orchestrator'):
        return notice(request,'Cette investigation ne contient pas de trace agentique.')
    inv=advance(request.user,pk)
    review_completed(inv)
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
