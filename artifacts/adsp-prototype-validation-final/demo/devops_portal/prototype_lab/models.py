import uuid
from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError
from delivery.models import payload_check
from workflow.services.portal import require_public_content

class PrototypeRun(models.Model):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    owner=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    idea=models.CharField(max_length=4)
    scenario=models.CharField(max_length=20)
    request_key=models.UUIDField(unique=True)
    created_at=models.DateTimeField(auto_now_add=True)
    source=models.CharField(max_length=20,default='DEMO_FIXTURE',editable=False)
    state=models.CharField(max_length=20,default='RUNNING')
    inputs=models.JSONField(default=dict,blank=True)
    result=models.JSONField(default=dict,blank=True)
    trace=models.JSONField(default=list,blank=True)
    input_sha256=models.CharField(max_length=64,blank=True)
    result_sha256=models.CharField(max_length=64,blank=True)
    duration_ms=models.PositiveIntegerField(default=0)
    class Meta:
        permissions=[('run_fixture','Run fixed local demonstration fixtures')]
        constraints=[models.CheckConstraint(condition=models.Q(source='DEMO_FIXTURE'),name='lab_fixture_only')]
    def clean(self):
        from .catalog import IDEAS
        from .adapters import scenario_keys
        if self.idea not in IDEAS or self.scenario not in scenario_keys(self.idea) or self.source!='DEMO_FIXTURE':raise ValidationError('invalid_lab_scope')
        for v in (self.inputs,self.result,{'steps':self.trace}):
            payload_check(v);require_public_content(v)
    def save(self,*a,**kw):
        self.full_clean();return super().save(*a,**kw)
