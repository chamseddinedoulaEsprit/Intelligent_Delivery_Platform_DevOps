"""Local project/repository management only. No backend token or role required."""
from functools import wraps
from django.core.paginator import Paginator
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods, require_POST

from console.identity import require_user
from .forms import ProjectForm, RepositoryForm, CommitImportForm, RepositoryValidationForm
from .models import Repository, Commit
from .services.projects import get_owned_project, owned_projects
from .services.portal import (PortalInputError, require_public_content, display_text,
    owned_repository, create_user_project, add_repository, validate_repository,
    import_repository_commits)


def django_identity(view):
    @wraps(view)
    def guarded(request, *args, **kwargs):
        require_user(request.user)
        return view(request, *args, **kwargs)
    return guarded


@sensitive_variables('value')
def _sensitive_values(request):
    value = request.session.get('backend_authorization') or {}
    value = value.get('token') if isinstance(value, dict) else None
    return (value,) if isinstance(value, str) else ()


@sensitive_variables('submitted')
def _form(request, form_type):
    if request.method != 'POST':
        return form_type()
    allowed = set(form_type.base_fields) | {'csrfmiddlewaretoken'}
    # Reject injected fields and repeated values without reflecting them in HTML.
    try:
        if set(request.POST) - allowed or any(len(v) != 1 for k, v in request.POST.lists()):
            raise PortalInputError('Champs inattendus ou répétés : formulaire refusé.')
        submitted = {k: v for k, v in request.POST.items() if k != 'csrfmiddlewaretoken'}
        require_public_content(submitted, sensitive_values=_sensitive_values(request))
    except PortalInputError as exc:
        form = form_type({})
        form.is_valid()
        form.add_error(None, str(exc))
        return form
    return form_type(request.POST)


def _project_context(request, project):
    sensitive = _sensitive_values(request)
    return {'id': project.pk, 'name': display_text(project.name, sensitive_values=sensitive),
            'description': display_text(project.description, sensitive_values=sensitive),
            'slug': display_text(project.slug, sensitive_values=sensitive), 'archived': project.archived}


@django_identity
@require_http_methods(['GET'])
def project_list(request):
    page = Paginator(owned_projects(request.user).order_by('name', 'pk'), 20).get_page(request.GET.get('page'))
    return render(request, 'workflow/project_list.html', {'page': page,
        'projects': [_project_context(request, p) for p in page.object_list]})


@sensitive_post_parameters()
@django_identity
@require_http_methods(['GET', 'POST'])
def project_create(request):
    form = _form(request, ProjectForm)
    if request.method == 'POST' and form.is_valid():
        try:
            project = create_user_project(request.user, **form.cleaned_data,
                                          sensitive_values=_sensitive_values(request))
            return HttpResponseRedirect(reverse('workflow:project_detail', args=[project.pk]))
        except PortalInputError as exc:
            form.add_error(None, str(exc))
    return render(request, 'workflow/project_form.html', {'form': form},
                  status=400 if request.method == 'POST' else 200)


@django_identity
@require_http_methods(['GET'])
def project_detail(request, project_id):
    project = get_owned_project(request.user, project_id)
    page = Paginator(Repository.objects.filter(project=project).order_by('name', 'pk'), 20).get_page(request.GET.get('page'))
    sensitive = _sensitive_values(request)
    return render(request, 'workflow/project_detail.html', {'project': _project_context(request, project),
        'page': page, 'repositories': [{'id': r.pk, 'name': display_text(r.name, sensitive_values=sensitive),
            'kind': r.kind, 'branch': display_text(r.default_branch, sensitive_values=sensitive)} for r in page.object_list]})


@sensitive_post_parameters()
@django_identity
@require_http_methods(['GET', 'POST'])
def repository_create(request, project_id):
    project = get_owned_project(request.user, project_id)
    form = _form(request, RepositoryForm)
    if request.method == 'POST' and form.is_valid():
        try:
            repository = add_repository(request.user, project.pk, **form.cleaned_data,
                                        sensitive_values=_sensitive_values(request))
            return HttpResponseRedirect(reverse('workflow:repository_detail', args=[project.pk, repository.pk]))
        except PortalInputError as exc:
            form.add_error(None, str(exc))
    return render(request, 'workflow/repository_form.html', {'form': form,
        'project': _project_context(request, project)}, status=400 if request.method == 'POST' else 200)


def _repository_page(request, repository, *, notice=None, form=None, status=200, has_more=None):
    page = Paginator(Commit.objects.filter(repository=repository).only(
        'sha', 'message', 'author_name', 'committed_at', 'metadata_sha256').order_by('-committed_at', 'sha'),
        25).get_page(request.GET.get('page'))
    sensitive = _sensitive_values(request)
    commits = [{'sha': c.sha, 'subject': display_text(c.message, sensitive_values=sensitive).split('\n', 1)[0][:180],
                'author': display_text(c.author_name, sensitive_values=sensitive),
                'committed_at': c.committed_at, 'metadata_sha256': c.metadata_sha256} for c in page.object_list]
    return render(request, 'workflow/repository_detail.html', {
        'project': _project_context(request, repository.project),
        'repository': {'id': repository.pk, 'name': display_text(repository.name, sensitive_values=sensitive),
            'path': display_text(repository.canonical_path, sensitive_values=sensitive),
            'kind': repository.kind, 'branch': display_text(repository.default_branch, sensitive_values=sensitive),
            'registration_status': repository.registration_status, 'last_scanned_at': repository.last_scanned_at},
        'page': page, 'commits': commits, 'notice': notice, 'has_more': has_more,
        'form': form if form is not None else CommitImportForm()}, status=status)


@django_identity
@require_http_methods(['GET'])
def repository_detail(request, project_id, repository_id):
    return _repository_page(request, owned_repository(request.user, project_id, repository_id))


@sensitive_post_parameters()
@django_identity
@require_POST
def repository_validate(request, project_id, repository_id):
    repository = owned_repository(request.user, project_id, repository_id)
    form = _form(request, RepositoryValidationForm)
    if not form.is_valid():
        return _repository_page(request, repository, notice='Formulaire de vérification refusé.', status=400)
    try:
        sha = validate_repository(request.user, project_id, repository_id)
        repository.refresh_from_db()
        return _repository_page(request, repository, notice='Lecture de la branche réussie. HEAD : ' + sha)
    except PortalInputError as exc:
        return _repository_page(request, repository, notice=str(exc), status=400)


@sensitive_post_parameters()
@django_identity
@require_POST
def repository_import(request, project_id, repository_id):
    repository = owned_repository(request.user, project_id, repository_id)
    form = _form(request, CommitImportForm)
    if form.is_valid():
        try:
            result = import_repository_commits(request.user, project_id, repository_id,
                limit=form.cleaned_data['limit'], sensitive_values=_sensitive_values(request))
            repository.refresh_from_db()
            return _repository_page(request, repository,
                notice=f"{len(result['commit_ids'])} commit(s) lu(s) ; les SHA existants ne sont pas dupliqués.",
                has_more=result['has_more'])
        except PortalInputError as exc:
            form.add_error(None, str(exc))
    return _repository_page(request, repository, form=form, status=400)
