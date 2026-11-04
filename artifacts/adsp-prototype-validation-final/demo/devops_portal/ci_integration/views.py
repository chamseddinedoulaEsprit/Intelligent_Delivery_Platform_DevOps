from django import forms
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect
from django.http import Http404
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.debug import sensitive_post_parameters
from workflow.views import django_identity
from workflow.models import Repository
from workflow.services.git_reader import GitReadError
from workflow.services.portal import PortalInputError
from delivery.views import notice
from .models import CIConnection, CIImport
from .services import bind, import_attempt, connection_for
from .client import GitHub, CIError

class BindForm(forms.Form):
    repository=forms.UUIDField()
    remote_name=forms.CharField(max_length=180,label='Dépôt public GitHub (owner/repo)')

class ImportForm(forms.Form):
    connection=forms.UUIDField()
    run_id=forms.IntegerField(min_value=1,max_value=2**63-1,label='Identifiant du run GitHub')
    attempt=forms.IntegerField(min_value=1,max_value=100000,label='Tentative GitHub')
    ci_token=forms.CharField(required=False,max_length=1024,widget=forms.PasswordInput,
        label='Jeton GitHub personnel facultatif — Actions en lecture',
        help_text='Utilisé pour cette demande seulement ; ni enregistré ni associé à votre identité Django.')

@django_identity
@require_GET
def index(request):
    links=CIConnection.objects.filter(repository__project__owner_user=request.user,
        repository__project__owner_key__isnull=True).select_related('repository')[:100]
    repositories=Repository.objects.filter(project__owner_user=request.user,
        project__owner_key__isnull=True,project__archived=False,kind='REAL',registration_status='VALID')[:100]
    binding=BindForm();binding.fields['repository'].widget=forms.Select(choices=[(r.pk,r.name) for r in repositories])
    importing=ImportForm(initial={'attempt':1})
    importing.fields['connection'].widget=forms.Select(choices=[(r.pk,r.remote_name) for r in links])
    rows=CIImport.objects.filter(connection__repository__project__owner_user=request.user,
        connection__repository__project__owner_key__isnull=True).select_related('pipeline','connection').order_by('-created_at')[:50]
    return render(request,'ci_integration/index.html',{'links':links,'rows':rows,'bind_form':binding,'import_form':importing})

@django_identity
@require_POST
def connect(request):
    form=BindForm(request.POST)
    if not form.is_valid():return notice(request,'Dépôt ou identifiant invalide.')
    try:bind(request.user,form.cleaned_data['repository'],form.cleaned_data['remote_name'])
    except (CIError,GitReadError,PortalInputError,ValidationError):
        return notice(request,'Liaison refusée : vérifier le dépôt local REAL et le nom GitHub public.')
    return redirect('ci:index')

@django_identity
@require_POST
@sensitive_post_parameters()
def collect(request):
    form=ImportForm(request.POST)
    if not form.is_valid():return notice(request,'Run ou tentative invalide.')
    try:
        link=connection_for(request.user,form.cleaned_data['connection'])
        api=GitHub(link.remote_name,token=form.cleaned_data['ci_token'])
        row=import_attempt(request.user,link.pk,form.cleaned_data['run_id'],form.cleaned_data['attempt'],client=api)
    except Http404:
        raise
    except Exception:
        # Never expose a debug traceback containing this request's transient credential.
        # The service's atomic write transaction rolls back; no automatic retry.
        return notice(request,'Import refusé : vérifier le commit local, les limites et l’accès à la tentative GitHub. Aucune analyse lancée.')
    from supervisor.auto_trigger import trigger_after_import
    trigger_after_import(request.user,row.pipeline)  # Plans only; never breaks the import.
    return redirect('delivery:pipeline',pk=row.pipeline_id)

@django_identity
@require_POST
def catalog(request,pk):
    link=connection_for(request.user,pk)
    try:data=GitHub(link.remote_name).catalog()
    except CIError:return notice(request,'Catalogue CI indisponible ou quota atteint.')
    return render(request,'ci_integration/catalog.html',{'link':link,'catalog':data})
