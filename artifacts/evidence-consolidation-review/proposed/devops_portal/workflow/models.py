"""Phase 1A domain only. No authentication or analyzer behavior is implemented here."""
import hashlib
import json
import os
import re
import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q

SHA256 = RegexValidator(r'\A[0-9a-f]{64}\Z', 'Expected a lowercase SHA256.')
GIT_SHA = RegexValidator(r'\A(?:[0-9a-f]{40}|[0-9a-f]{64})\Z', 'Expected a complete Git object ID.')


class DomainModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class Project(DomainModel):
    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=160)
    description = models.TextField(blank=True)
    owner_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    owner_key = models.CharField(max_length=64, validators=[SHA256], null=True, blank=True)
    archived = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=(Q(owner_user__isnull=False, owner_key__isnull=True) | Q(owner_user__isnull=True, owner_key__isnull=False)), name='wf_project_one_owner'),
            models.UniqueConstraint(fields=['owner_user', 'slug'], condition=Q(owner_user__isnull=False), name='wf_project_user_slug'),
            models.UniqueConstraint(fields=['owner_key', 'slug'], condition=Q(owner_key__isnull=False), name='wf_project_key_slug'),
        ]

    def clean(self):
        if not self.name.strip():
            raise ValidationError({'name': 'Project name cannot be blank.'})


class Repository(DomainModel):
    class Kind(models.TextChoices):
        SIMULATION = 'SIMULATION'
        REAL = 'REAL'

    class Status(models.TextChoices):
        PENDING = 'PENDING'
        VALID = 'VALID'
        REJECTED = 'REJECTED'
        ARCHIVED = 'ARCHIVED'

    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name='repositories')
    name = models.CharField(max_length=160)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    canonical_path = models.TextField()
    path_key = models.CharField(max_length=64, validators=[SHA256], editable=False, unique=True)
    default_branch = models.CharField(max_length=255, default='main')
    manifest_path = models.CharField(max_length=512, null=True, blank=True)
    manifest_sha256 = models.CharField(max_length=64, validators=[SHA256], null=True, blank=True)
    registration_status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    validation_error = models.TextField(blank=True)
    last_scanned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['project', 'name'], name='wf_repository_project_name')]

    def clean(self):
        path = Path(self.canonical_path)
        if not path.is_absolute() or str(path.resolve()) != str(path):
            raise ValidationError({'canonical_path': 'Expected an absolute, canonical path.'})
        self.path_key = hashlib.sha256(os.path.normcase(str(path)).encode('utf-8')).hexdigest()
        if not self.name.strip():
            raise ValidationError({'name': 'Repository name cannot be blank.'})
        if self.manifest_path is not None:
            from .services.git_reader import validate_file_path
            try:
                validate_file_path(self.manifest_path)
            except ValueError as exc:
                raise ValidationError({'manifest_path': str(exc)}) from exc
        if bool(self.manifest_path) != bool(self.manifest_sha256):
            raise ValidationError('Manifest path and hash must be supplied together.')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,254}', self.default_branch) or any(s in self.default_branch for s in ('..', '//', '@{')):
            raise ValidationError({'default_branch': 'Invalid branch name.'})
        if not self._state.adding:
            before = type(self).objects.filter(pk=self.pk).values('canonical_path', 'kind', 'project_id').first()
            if before and any(before[key] != getattr(self, key) for key in before):
                raise ValidationError('Repository location, kind and project are immutable; register a new repository.')

    def save(self, *args, **kwargs):
        # path_key is derived, not caller-controlled, and must exist before field validation.
        self.path_key = hashlib.sha256(os.path.normcase(str(Path(self.canonical_path))).encode('utf-8')).hexdigest()
        return super().save(*args, **kwargs)


class Commit(DomainModel):
    repository = models.ForeignKey(Repository, on_delete=models.PROTECT, related_name='commits')
    sha = models.CharField(max_length=64, validators=[GIT_SHA])
    parent_shas = models.JSONField(default=list, blank=True)
    author_name = models.CharField(max_length=255)
    author_email = models.CharField(max_length=320, blank=True)
    committer_name = models.CharField(max_length=255)
    committer_email = models.CharField(max_length=320, blank=True)
    authored_at = models.DateTimeField()
    committed_at = models.DateTimeField()
    message = models.TextField(max_length=65536)
    changed_files = models.JSONField(default=list, blank=True)
    metadata_sha256 = models.CharField(max_length=64, validators=[SHA256])
    corrects_commit = models.ForeignKey('self', on_delete=models.PROTECT, null=True, blank=True, related_name='corrections')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['repository', 'sha'], name='wf_commit_repository_sha'),
            models.CheckConstraint(condition=~Q(id=models.F('corrects_commit_id')), name='wf_commit_not_own_correction'),
        ]

    def clean(self):
        if not isinstance(self.parent_shas, list) or len(self.parent_shas) > 32:
            raise ValidationError({'parent_shas': 'Expected at most 32 parent object IDs.'})
        for parent in self.parent_shas:
            GIT_SHA(parent)
        if len(set(self.parent_shas)) != len(self.parent_shas) or self.sha in self.parent_shas:
            raise ValidationError({'parent_shas': 'Duplicate or self parent.'})
        if not isinstance(self.changed_files, list) or len(self.changed_files) > 200:
            raise ValidationError({'changed_files': 'Expected at most 200 changed files.'})
        if self.corrects_commit_id:
            if self.corrects_commit_id == self.id or self.corrects_commit.repository_id != self.repository_id:
                raise ValidationError({'corrects_commit': 'Correction must reference another commit of the same repository.'})
        if not self._state.adding:
            before = type(self).objects.filter(pk=self.pk).values().first()
            mutable = {'created_at', 'updated_at', 'corrects_commit_id'}
            if before and any(before[f.attname] != getattr(self, f.attname) for f in self._meta.concrete_fields if f.attname not in mutable):
                raise ValidationError('Observed commit metadata is immutable.')

    @staticmethod
    def hash_metadata(payload):
        return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()

# Phase 1D models live separately; existing domain models remain unchanged.
from .pipeline_models import PipelineRun, JobRun, JobDependency
