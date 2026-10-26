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

class StartForm(forms.Form):
    request_key=forms.UUIDField(widget=forms.HiddenInput)
    goal=forms.ChoiceField(choices=[(k,v) for k,v in zip(GOALS,(
        'Comprendre cet échec de pipeline','Aider le développeur','Investiguer un incident',
        'Vérifier la sécurité','Comprendre les livraisons'))])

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
