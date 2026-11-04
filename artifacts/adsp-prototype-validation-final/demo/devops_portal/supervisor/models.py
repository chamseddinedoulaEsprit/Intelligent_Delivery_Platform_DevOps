import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from workflow.models import DomainModel
from delivery.models import payload_check
from workflow.services.portal import require_public_content

GOALS = ('failed_pipeline', 'developer', 'investigation', 'security', 'delivery')
STATES = ('RUNNING', 'WAITING_APPROVAL', 'WAITING_RESULTS', 'COMPLETED', 'PARTIAL', 'BLOCKED', 'TIMED_OUT', 'CANCELLED')
TERMINAL = frozenset(('COMPLETED', 'PARTIAL', 'BLOCKED', 'TIMED_OUT', 'CANCELLED'))
STEP_STATES = ('PENDING', 'WAITING_APPROVAL', 'WAITING_RESULTS', 'REQUESTING', 'SUCCEEDED', 'BLOCKED', 'FAILED', 'SKIPPED')

class Investigation(DomainModel):
    pipeline = models.ForeignKey('workflow.PipelineRun', on_delete=models.PROTECT, related_name='investigations')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    request_key = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    goal = models.CharField(max_length=24, choices=[(x,x) for x in GOALS])
    status = models.CharField(max_length=24, choices=[(x,x) for x in STATES], default='RUNNING')
    started_at = models.DateTimeField()
    deadline_at = models.DateTimeField()
    finished_at = models.DateTimeField(null=True, blank=True)
    tool_calls = models.PositiveSmallIntegerField(default=0)
    planning_source = models.CharField(max_length=24, default='deterministic')
    summary = models.JSONField(default=dict, blank=True)
    stop_reason = models.CharField(max_length=80, blank=True)
    authorizes_execution = models.BooleanField(default=False, editable=False)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(authorizes_execution=False), name='sup_advisory_only'),
            models.CheckConstraint(condition=models.Q(tool_calls__lte=15), name='sup_tool_budget'),
            models.CheckConstraint(condition=models.Q(deadline_at__gte=models.F('started_at')), name='sup_deadline_order'),
            models.CheckConstraint(condition=models.Q(finished_at__isnull=True)|models.Q(finished_at__gte=models.F('started_at')), name='sup_finish_order'),
        ]

    def clean(self):
        if self.requested_by_id != self.pipeline.repository.project.owner_user_id or self.pipeline.repository.project.owner_key is not None:
            raise ValidationError('investigation_owner_mismatch')
        # The established Supervisor still creates 120-second investigations;
        # the demo-only agentic outer loop may reserve up to 180 seconds.
        if (self.deadline_at-self.started_at).total_seconds() > 180 or self.authorizes_execution:
            raise ValidationError('investigation_budget_or_execution')
        payload_check(self.summary)
        require_public_content(self.stop_reason)

class InvestigationStep(DomainModel):
    investigation = models.ForeignKey(Investigation, on_delete=models.PROTECT, related_name='steps')
    ordinal = models.PositiveSmallIntegerField()
    objective = models.CharField(max_length=160)
    tool = models.CharField(max_length=48)
    agent_role = models.CharField(max_length=24, blank=True)
    depends_on = models.JSONField(default=list, blank=True)
    analysis = models.ForeignKey('delivery.AnalysisRun', on_delete=models.PROTECT, null=True, blank=True)
    event = models.ForeignKey('delivery.WorkflowEvent', on_delete=models.PROTECT, null=True, blank=True)
    analyzer = models.CharField(max_length=4, blank=True)
    evidence_ids = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=24, choices=[(x,x) for x in STEP_STATES], default='PENDING')
    result = models.JSONField(default=dict, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    duration_ms = models.PositiveIntegerField(default=0)
    error_code = models.CharField(max_length=80, blank=True)
    stop_reason = models.CharField(max_length=80, blank=True)
    request_started_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['ordinal']
        constraints = [
            models.UniqueConstraint(fields=['investigation','ordinal'], name='sup_step_once'),
            models.CheckConstraint(condition=models.Q(ordinal__gte=1,ordinal__lte=10), name='sup_step_budget'),
        ]

    def clean(self):
        from .registry import TOOLS, ROLES
        if self.tool not in TOOLS or (self.agent_role and self.agent_role not in ROLES):
            raise ValidationError('unknown_supervisor_tool_or_role')
        if not isinstance(self.depends_on,list) or any(type(x) is not int or x < 1 or x >= self.ordinal for x in self.depends_on):
            raise ValidationError('invalid_supervisor_dag')
        if len(set(self.depends_on)) != len(self.depends_on) or self.investigation.steps.filter(ordinal__in=self.depends_on).count()!=len(self.depends_on):
            raise ValidationError('missing_supervisor_dependency')
        if self.event_id and self.event.pipeline_id != self.investigation.pipeline_id:
            raise ValidationError('step_event_scope')
        if self.analysis_id and (self.analysis.event.pipeline_id != self.investigation.pipeline_id or self.analysis.event_id != self.event_id or self.analysis.analyzer != self.analyzer):
            raise ValidationError('step_analysis_scope')
        if self.analyzer:
            from delivery.registry import SPECS
            if self.analyzer not in SPECS or self.agent_role!=SPECS[self.analyzer].objective:
                raise ValidationError('step_analyzer_role')
        from delivery.models import Artifact, encoded
        if not isinstance(self.evidence_ids,list) or len(self.evidence_ids)>32 or Artifact.objects.filter(pipeline_id=self.investigation.pipeline_id,pk__in=self.evidence_ids).count()!=len(set(self.evidence_ids)):
            raise ValidationError('step_evidence_scope')
        payload_check(self.result)
        if len(encoded(self.result))>65536:
            raise ValidationError('tool_output_budget')
        require_public_content([self.objective,self.error_code,self.stop_reason])
