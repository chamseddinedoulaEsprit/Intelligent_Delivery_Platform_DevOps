import hashlib
import json
from django.core.exceptions import ValidationError
from django.db import models
from workflow.models import DomainModel, SHA256
from workflow.pipeline_models import RunModel
from workflow.services.portal import require_public_content
from .registry import ARTIFACT_TYPES, EVENT_TYPES, SPECS


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')


def payload_check(value):
    try:
        if not isinstance(value, dict) or len(encoded(value)) > 196608:
            raise ValueError()
        require_public_content(value)
    except (ValueError, TypeError, RecursionError):
        raise ValidationError('invalid_large_or_sensitive_payload') from None


class Artifact(RunModel):
    """Immutable, bounded JSON evidence; the hash proves integrity, not truth."""
    pipeline = models.ForeignKey('workflow.PipelineRun', on_delete=models.PROTECT, related_name='evidence')
    job = models.ForeignKey('workflow.JobRun', on_delete=models.PROTECT, null=True, blank=True)
    kind = models.CharField(max_length=32, choices=[(k, k) for k in ARTIFACT_TYPES])
    payload = models.JSONField(default=dict)
    sha256 = models.CharField(max_length=64, validators=[SHA256], editable=False)
    producer = models.CharField(max_length=80)
    origin = models.CharField(max_length=24, choices=[(k, k) for k in ('MEASURED_SIMULATION', 'USER_IMPORT', 'SYNTHETIC_TEST')])
    observed_at = models.DateTimeField()
    dedup_key = models.CharField(max_length=64, unique=True, validators=[SHA256])

    def clean(self):
        payload_check(self.payload)
        require_public_content(self.producer)
        if self.sha256 != hashlib.sha256(encoded(self.payload)).hexdigest():
            raise ValidationError('artifact_hash_mismatch')
        if self.job_id and self.job.pipeline_run_id != self.pipeline_id:
            raise ValidationError('artifact_job_scope_mismatch')
        if self.origin == 'MEASURED_SIMULATION' and self.pipeline.repository.kind != 'SIMULATION':
            raise ValidationError('simulation_origin_requires_simulation')


class WorkflowEvent(RunModel):
    pipeline = models.ForeignKey('workflow.PipelineRun', on_delete=models.PROTECT, related_name='events')
    job = models.ForeignKey('workflow.JobRun', on_delete=models.PROTECT, null=True, blank=True)
    kind = models.CharField(max_length=32, choices=[(k, k) for k in EVENT_TYPES])
    event_key = models.CharField(max_length=100)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['pipeline', 'event_key'], name='delivery_event_once')]

    def clean(self):
        if self.job_id and self.job.pipeline_run_id != self.pipeline_id:
            raise ValidationError('event_job_scope_mismatch')


class AnalysisRun(DomainModel):
    event = models.ForeignKey(WorkflowEvent, on_delete=models.PROTECT, related_name='analyses')
    analyzer = models.CharField(max_length=4, choices=[(k, k) for k in SPECS])
    status = models.CharField(max_length=24, default='WAITING_DATA', choices=[(k, k) for k in (
        'WAITING_DATA', 'READY', 'QUEUED', 'RUNNING', 'SUCCEEDED', 'NEEDS_DATA', 'FAILED', 'CANCELLED')])
    evidence_ids = models.JSONField(default=list, blank=True)
    input_snapshot = models.JSONField(default=dict, blank=True)
    missing = models.JSONField(default=list, blank=True)
    backend_run = models.ForeignKey('console.WorkflowRun', on_delete=models.PROTECT, null=True, blank=True)
    result = models.JSONField(default=dict, blank=True)
    engine_observed = models.CharField(max_length=160, default='Non exécuté')
    error_code = models.CharField(max_length=80, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['event', 'analyzer'], name='delivery_analysis_once')]

    def clean(self):
        from console.identity import owner_for_user
        payload_check(self.input_snapshot)
        payload_check(self.result)
        require_public_content([self.missing, self.error_code, self.engine_observed])
        if self.backend_run_id and self.backend_run.owner != owner_for_user(self.event.pipeline.repository.project.owner_user):
            raise ValidationError('analysis_backend_owner_mismatch')
        try:
            count = Artifact.objects.filter(pk__in=self.evidence_ids, pipeline=self.event.pipeline).count()
        except (ValueError, ValidationError):
            raise ValidationError('invalid_evidence_ids') from None
        if count != len(set(self.evidence_ids)):
            raise ValidationError('analysis_evidence_scope_mismatch')


class InterventionProposal(RunModel):
    pipeline = models.ForeignKey('workflow.PipelineRun', on_delete=models.PROTECT, related_name='interventions')
    title = models.CharField(max_length=160)
    action_artifact = models.ForeignKey(Artifact, on_delete=models.PROTECT)
    authorizes_execution = models.BooleanField(default=False, editable=False)
    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(authorizes_execution=False), name='delivery_no_execution')]

    def clean(self):
        require_public_content(self.title)
        if self.authorizes_execution or self.action_artifact.pipeline_id != self.pipeline_id or self.action_artifact.kind != 'ACTION_PROPOSAL':
            raise ValidationError('invalid_consultative_intervention')


class ExecutionTicket(DomainModel):
    """Explicit local-run request; importing an existing pipeline never executes it."""
    pipeline = models.OneToOneField('workflow.PipelineRun', on_delete=models.PROTECT)
    status = models.CharField(max_length=12, default='QUEUED', choices=[(k, k) for k in ('QUEUED', 'RUNNING', 'DONE', 'FAILED')])
    error_code = models.CharField(max_length=80, blank=True)

    def clean(self):
        if self.pipeline.mode != 'LOCAL_DEMO' or self.pipeline.repository.kind != 'SIMULATION':
            raise ValidationError('execution_ticket_requires_local_simulation')
