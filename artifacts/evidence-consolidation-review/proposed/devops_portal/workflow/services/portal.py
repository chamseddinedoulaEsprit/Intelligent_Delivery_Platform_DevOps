"""Ownership-bound portal operations; all Git work stays in the phase 1A reader."""
from pathlib import Path
import re

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from console.authorization import safe_payload
from workflow.models import Repository
from .projects import create_project, get_owned_project
from .git_reader import GitReader, GitReadError, register_repository, MAX_COMMITS

INPUT_ERROR = 'Enregistrement impossible : données invalides, doublon ou dépôt indisponible.'
READ_ERROR = 'Lecture impossible : dépôt, branche ou racine indisponible, format refusé ou budget dépassé.'
SENSITIVE_ERROR = 'Contenu potentiellement sensible refusé. Retirez les secrets avant de continuer.'
_SECRET_PATTERN = re.compile(
    r'-----BEGIN [A-Z ]*PRIVATE KEY-----|'
    r'\b[a-z][a-z0-9+.-]{0,31}://[^\s/@]{0,1024}(?::[^\s/@]{0,1024})?@|'
    r'\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16})\b',
    re.IGNORECASE)


class PortalInputError(ValueError):
    """Static, displayable message; never wrap Git stderr or submitted values."""


def require_public_content(value, *, sensitive_values=()):
    """Reuse existing redaction as a rejection guard, never alter hashed facts.

    Only known credentials and recognized patterns can be detected; this is not
    an exhaustive arbitrary-secret detector. No secret is logged or persisted.
    """
    try:
        changed = safe_payload(value) != value
    except (ValueError, TypeError, RecursionError):
        raise PortalInputError(SENSITIVE_ERROR) from None
    if changed:
        raise PortalInputError(SENSITIVE_ERROR)
    if isinstance(value, dict):
        values = value.values()
    elif isinstance(value, (tuple, list)):
        values = value
    elif isinstance(value, str):
        if _SECRET_PATTERN.search(value) or any(s and s in value for s in sensitive_values):
            raise PortalInputError(SENSITIVE_ERROR)
        return
    else:
        return
    for item in values:
        require_public_content(item, sensitive_values=sensitive_values)


def display_text(value, *, sensitive_values=()):
    """Legacy observations may predate the portal guard; never mutate them."""
    try:
        require_public_content(value, sensitive_values=sensitive_values)
    except PortalInputError:
        return '[Métadonnée potentiellement sensible masquée]'
    return value


def owned_repository(user, project_id, repository_id):
    project = get_owned_project(user, project_id)
    return get_object_or_404(Repository.objects.filter(project=project), pk=repository_id)


def _writable_project(user, project_id):
    project = get_owned_project(user, project_id)
    if project.archived:
        raise PortalInputError('Ce projet est archivé ; aucune nouvelle écriture n’est permise.')
    return project


def create_user_project(user, *, name, slug, description='', sensitive_values=()):
    require_public_content([name, slug, description], sensitive_values=sensitive_values)
    try:
        with transaction.atomic():
            return create_project(user, name=name, slug=slug, description=description)
    except (ValidationError, IntegrityError):
        raise PortalInputError(INPUT_ERROR) from None


def _local_path(path):
    # Fail before filesystem access on URLs, UNC/network paths and option input.
    # Root containment and symlink/metadata checks remain the reader's policy.
    if not isinstance(path, str) or not path or len(path.encode('utf-8')) > 4096:
        raise PortalInputError(INPUT_ERROR)
    if (any(ord(c) < 32 for c in path) or path.startswith(('//', '\\\\')) or
            '://' in path or not Path(path).is_absolute() or '..' in Path(path).parts):
        raise PortalInputError(INPUT_ERROR)
    return path


class _PublicMetadataReader(GitReader):
    """Add only a pre-persistence guard; do not copy import or Git mechanics."""
    def __init__(self, *args, sensitive_values=(), **kwargs):
        self._sensitive_values = sensitive_values
        super().__init__(*args, **kwargs)

    def read_commit(self, sha):
        payload = super().read_commit(sha)
        require_public_content(payload, sensitive_values=self._sensitive_values)
        return payload


def add_repository(user, project_id, *, name, path, kind, default_branch='main', sensitive_values=()):
    project = _writable_project(user, project_id)  # Ownership BEFORE any Git/filesystem read.
    require_public_content([name, path, kind, default_branch], sensitive_values=sensitive_values)
    _local_path(path)
    if kind not in Repository.Kind.values:
        raise PortalInputError(INPUT_ERROR)
    try:
        with transaction.atomic():
            repository = register_repository(project=project, name=name, path=path,
                                             kind=kind, default_branch=default_branch)
            # An absent/default branch also rolls registration back, including empty repos.
            GitReader(repository.pk, project_id=project.pk).resolve_branch()
            repository.last_scanned_at = timezone.now()
            repository.save(update_fields=['last_scanned_at', 'updated_at'])
            return repository
    except (GitReadError, OSError, ValidationError, IntegrityError):
        raise PortalInputError(INPUT_ERROR) from None


def validate_repository(user, project_id, repository_id):
    repository = owned_repository(user, project_id, repository_id)
    _writable_project(user, project_id)
    try:
        sha = GitReader(repository.pk, project_id=repository.project_id).resolve_branch()
        repository.last_scanned_at = timezone.now()
        repository.save(update_fields=['last_scanned_at', 'updated_at'])
        return sha
    except (GitReadError, OSError, ValidationError, Repository.DoesNotExist):
        raise PortalInputError(READ_ERROR) from None


def import_repository_commits(user, project_id, repository_id, *, limit=25, sensitive_values=()):
    repository = owned_repository(user, project_id, repository_id)
    _writable_project(user, project_id)
    if type(limit) is not int or not 1 <= limit <= MAX_COMMITS:
        raise PortalInputError('La limite doit être un entier compris entre 1 et 100.')
    try:
        with transaction.atomic():
            reader = _PublicMetadataReader(repository.pk, project_id=repository.project_id,
                                            sensitive_values=sensitive_values)
            result = reader.import_commits(limit=limit)
            repository.last_scanned_at = timezone.now()
            repository.save(update_fields=['last_scanned_at', 'updated_at'])
            return result
    except (GitReadError, OSError, ValidationError, IntegrityError, Repository.DoesNotExist):
        raise PortalInputError(READ_ERROR) from None
