"""Phase 1D domain. Ordinary ORM updates of observed runs are forbidden."""
import uuid
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, F
from .models import DomainModel, Repository, SHA256


class RunQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError('use_pipeline_transition_service')

    def bulk_update(self, *args, **kwargs):
        raise ValidationError('run_bulk_update_forbidden')

    def bulk_create(self, *args, **kwargs):
        raise ValidationError('run_bulk_create_forbidden')

    def delete(self):
        raise ValidationError('run_history_delete_forbidden')


class RunModel(DomainModel):
    objects = RunQuerySet.as_manager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError('use_pipeline_transition_service')
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError('run_history_delete_forbidden')


class PipelineRun(RunModel):
    class Trigger(models.TextChoices):
        MANUAL = 'MANUAL'
        COMMIT = 'COMMIT'
        RERUN = 'RERUN'

    class Mode(models.TextChoices):
        LOCAL_DEMO = 'LOCAL_DEMO'
        OBSERVED_IMPORT = 'OBSERVED_IMPORT'

    class Status(models.TextChoices):
        QUEUED = 'QUEUED'
        RUNNING = 'RUNNING'
        SUCCEEDED = 'SUCCEEDED'
        FAILED = 'FAILED'
        COMPLETED_WITH_ERRORS = 'COMPLETED_WITH_ERRORS'
        CANCELLED = 'CANCELLED'
        WAITING_ARTIFACT = 'WAITING_ARTIFACT'

    repository = models.ForeignKey('workflow.Repository', on_delete=models.PROTECT, related_name='pipeline_runs')
    commit = models.ForeignKey('workflow.Commit', on_delete=models.PROTECT, related_name='pipeline_runs')
    manifest_artifact = models.UUIDField(null=True, blank=True, editable=False)
    trigger = models.CharField(max_length=8, choices=Trigger.choices, default=Trigger.MANUAL)
    mode = models.CharField(max_length=16, choices=Mode.choices)
    request_key = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    request_fingerprint = models.CharField(max_length=64, validators=[SHA256], editable=False)
    manifest_snapshot = models.JSONField(default=dict, blank=True)
    manifest_sha256 = models.CharField(max_length=64, validators=[SHA256], null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.QUEUED)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    rerun_of = models.ForeignKey('self', on_delete=models.PROTECT, null=True, blank=True, related_name='reruns')
    failure_summary = models.CharField(max_length=240, blank=True)
    cancel_requested = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(manifest_artifact__isnull=True), name='wf_pipeline_artifact_reserved'),
            models.CheckConstraint(condition=~Q(id=F('rerun_of_id')), name='wf_pipeline_not_self_rerun'),
            models.CheckConstraint(condition=Q(finished_at__isnull=True) | Q(started_at__isnull=True) | Q(finished_at__gte=F('started_at')), name='wf_pipeline_dates'),
        ]

    def clean(self):
        if self.mode == self.Mode.OBSERVED_IMPORT and self.manifest_snapshot.get('provider') == 'github_actions':
            from ci_integration.validation import observed_pipeline
            return observed_pipeline(self)
        from .services.pipeline_manifest import validate_manifest, digest
        from .services.portal import require_public_content
        if self.commit_id and self.repository_id and self.commit.repository_id != self.repository_id:
            raise ValidationError('pipeline_commit_repository_mismatch')
        if self.mode == self.Mode.LOCAL_DEMO and self.repository.kind != Repository.Kind.SIMULATION:
            raise ValidationError('local_demo_requires_simulation')
        if self.manifest_artifact is not None:
            raise ValidationError('artifact_reserved_for_later_phase')
        if bool(self.rerun_of_id) != (self.trigger == self.Trigger.RERUN):
            raise ValidationError('rerun_requires_explicit_parent')
        if self.rerun_of_id and (self.rerun_of_id == self.id or self.rerun_of.repository_id != self.repository_id or self.rerun_of.commit_id != self.commit_id):
            raise ValidationError('rerun_scope_mismatch')
        if self.manifest_snapshot:
            validated = validate_manifest(self.manifest_snapshot)
            if validated != self.manifest_snapshot or digest(validated) != self.manifest_sha256:
                raise ValidationError('pipeline_manifest_hash_mismatch')
        elif self.manifest_sha256 is not None or self.status not in (self.Status.WAITING_ARTIFACT, self.Status.CANCELLED):
            raise ValidationError('pipeline_manifest_missing')
        if self.status in (self.Status.QUEUED, self.Status.WAITING_ARTIFACT) and (self.started_at or self.finished_at):
            raise ValidationError('pipeline_queued_dates')
        if self.status == self.Status.RUNNING and (not self.started_at or self.finished_at):
            raise ValidationError('pipeline_running_dates')
        if self.status in (self.Status.SUCCEEDED, self.Status.FAILED, self.Status.COMPLETED_WITH_ERRORS) and (not self.started_at or not self.finished_at):
            raise ValidationError('pipeline_terminal_dates')
        if self.status == self.Status.CANCELLED and not self.finished_at:
            raise ValidationError('pipeline_cancelled_date')
        require_public_content(self.failure_summary)


class JobRun(RunModel):
    class Stage(models.TextChoices):
        CHECKS = 'CHECKS'
        BUILD = 'BUILD'
        TESTS = 'TESTS'
        PREPARE = 'PREPARE'
        DEMO_DELIVERY = 'DEMO_DELIVERY'
        OBSERVE = 'OBSERVE'

    class Status(models.TextChoices):
        QUEUED = 'QUEUED'
        RUNNING = 'RUNNING'
        SUCCEEDED = 'SUCCEEDED'
        FAILED = 'FAILED'
        SKIPPED = 'SKIPPED'
        TIMED_OUT = 'TIMED_OUT'
        CANCELLED = 'CANCELLED'

    pipeline_run = models.ForeignKey(PipelineRun, on_delete=models.PROTECT, related_name='jobs')
    job_key = models.CharField(max_length=48)
    stage = models.CharField(max_length=16, choices=Stage.choices)
    attempt = models.PositiveSmallIntegerField(default=1)
    needs = models.ManyToManyField('self', through='JobDependency', symmetrical=False,
                                 through_fields=('job', 'prerequisite'), related_name='dependents')
    command_id = models.CharField(max_length=40, blank=True)
    timeout_s = models.PositiveSmallIntegerField(default=5)
    max_attempts = models.PositiveSmallIntegerField(default=1)
    execution_context = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.QUEUED)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    duration_ms = models.BigIntegerField(null=True, blank=True)
    exit_code = models.BigIntegerField(null=True, blank=True)
    skip_reason = models.CharField(max_length=120, blank=True)
    error_summary = models.CharField(max_length=240, blank=True)
    stdout = models.TextField(max_length=65536, blank=True)
    stderr = models.TextField(max_length=65536, blank=True)
    output_truncated = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['pipeline_run', 'job_key', 'attempt'], name='wf_job_attempt_unique'),
            models.CheckConstraint(condition=Q(attempt__gte=1, attempt__lte=3), name='wf_job_attempt_range'),
            models.CheckConstraint(condition=Q(duration_ms__isnull=True) | Q(duration_ms__gte=0), name='wf_job_duration_nonnegative'),
            models.CheckConstraint(condition=Q(finished_at__isnull=True) | Q(started_at__isnull=True) | Q(finished_at__gte=F('started_at')), name='wf_job_dates'),
        ]

    def clean(self):
        if self.pipeline_run.mode == 'OBSERVED_IMPORT' and self.pipeline_run.manifest_snapshot.get('provider') == 'github_actions':
            from ci_integration.validation import observed_job
            return observed_job(self)
        from .services.pipeline_commands import COMMANDS
        from .services.pipeline_manifest import KEY, validate_context
        from .services.portal import require_public_content
        if not KEY.fullmatch(self.job_key) or COMMANDS.get(self.command_id) != self.stage or not 1 <= self.timeout_s <= 10 or not 1 <= self.max_attempts <= 3 or self.attempt > self.max_attempts:
            raise ValidationError('job_definition_invalid')
        validate_context(self.execution_context)
        if self.execution_context and (self.execution_context['commit_sha'] != self.pipeline_run.commit.sha or self.execution_context['manifest_sha256'] != self.pipeline_run.manifest_sha256 or self.execution_context['command_id'] != self.command_id):
            raise ValidationError('job_context_scope_mismatch')
        if self.status == self.Status.QUEUED and any(v is not None for v in (self.started_at, self.finished_at, self.duration_ms, self.exit_code)):
            raise ValidationError('job_queued_execution_fields')
        if self.status == self.Status.RUNNING and (not self.started_at or self.finished_at or self.duration_ms is not None or self.exit_code is not None):
            raise ValidationError('job_running_dates')
        if self.status in (self.Status.SUCCEEDED, self.Status.FAILED, self.Status.TIMED_OUT) and (not self.started_at or not self.finished_at or self.duration_ms is None):
            raise ValidationError('job_terminal_execution_fields')
        if self.status == self.Status.SUCCEEDED and self.exit_code != 0:
            raise ValidationError('job_success_requires_exit_zero')
        if self.status == self.Status.FAILED and self.exit_code == 0:
            raise ValidationError('job_failed_with_exit_zero')
        if self.status == self.Status.SKIPPED and (not self.finished_at or not self.skip_reason or self.started_at or self.duration_ms is not None or self.exit_code is not None):
            raise ValidationError('job_skipped_fields')
        if self.status == self.Status.CANCELLED and not self.finished_at:
            raise ValidationError('job_cancelled_date')
        if self._state.adding:
            spec = next((s for s in self.pipeline_run.manifest_snapshot.get('jobs', []) if s['job_key'] == self.job_key), None)
            if not spec or any(getattr(self, key) != spec[key] for key in ('stage', 'command_id', 'timeout_s', 'max_attempts')) or self.status != 'QUEUED' or self.pipeline_run.status not in ('QUEUED', 'RUNNING'):
                raise ValidationError('job_must_match_active_manifest')
            previous = type(self).objects.filter(pipeline_run=self.pipeline_run, job_key=self.job_key).order_by('-attempt').first()
            if (previous is None and self.attempt != 1) or (previous and (self.attempt != previous.attempt + 1 or previous.status not in ('FAILED', 'TIMED_OUT') or self.pipeline_run.status != 'RUNNING')):
                raise ValidationError('job_attempt_sequence')
        if len(self.stdout.encode('utf-8')) + len(self.stderr.encode('utf-8')) > 65536:
            raise ValidationError('job_output_budget')
        require_public_content([self.skip_reason, self.error_summary, self.stdout, self.stderr])


class DependencyQuerySet(models.QuerySet):
    def bulk_create(self, objs, **kwargs):
        from django.db import transaction
        if kwargs.get('ignore_conflicts') or kwargs.get('update_conflicts'):
            raise ValidationError('dependency_conflict_override_forbidden')
        with transaction.atomic(using=self.db):
            for obj in objs:
                obj.save(force_insert=True, using=self.db)
        return objs  # Sequential validation sees all earlier edges in the batch.

    def update(self, **kwargs):
        raise ValidationError('dependency_update_forbidden')

    def bulk_update(self, *args, **kwargs):
        raise ValidationError('dependency_update_forbidden')

    def delete(self):
        raise ValidationError('use_pipeline_graph_service')


class JobDependency(DomainModel):
    job = models.ForeignKey(JobRun, on_delete=models.PROTECT, related_name='dependency_edges')
    prerequisite = models.ForeignKey(JobRun, on_delete=models.PROTECT, related_name='dependent_edges')
    objects = DependencyQuerySet.as_manager()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['job', 'prerequisite'], name='wf_job_dependency_unique'),
            models.CheckConstraint(condition=~Q(job=F('prerequisite')), name='wf_job_dependency_not_self'),
        ]

    def clean(self):
        if self.job_id == self.prerequisite_id or self.job.job_key == self.prerequisite.job_key or self.job.pipeline_run_id != self.prerequisite.pipeline_run_id:
            raise ValidationError('dependency_scope_or_self')
        if self.job.status != JobRun.Status.QUEUED:
            raise ValidationError('dependency_for_started_job_immutable')
        seen, pending = set(), [self.prerequisite_id]
        while pending:
            current = pending.pop()
            if current == self.job_id:
                raise ValidationError('dependency_cycle')
            if current in seen:
                continue
            seen.add(current)
            if len(seen) > 36:
                raise ValidationError('dependency_budget')
            pending.extend(type(self).objects.filter(job_id=current).values_list('prerequisite_id', flat=True))

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError('dependency_update_forbidden')
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError('use_pipeline_graph_service')
