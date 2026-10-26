import hashlib
from django.db import models
from django.core.exceptions import ValidationError
from workflow.pipeline_models import RunModel
from workflow.models import SHA256
from delivery.models import encoded, payload_check
from .client import repository_name

class CIConnection(RunModel):
    repository=models.OneToOneField('workflow.Repository',on_delete=models.PROTECT,related_name='ci_connection')
    remote_name=models.CharField(max_length=180)
    remote_repository_id=models.PositiveBigIntegerField()

    def clean(self):
        if (repository_name(self.remote_name)!=self.remote_name or
            self.repository.kind!='REAL' or self.repository.registration_status!='VALID' or
            self.repository.project.archived or not self.remote_repository_id):
            raise ValidationError('invalid_ci_connection')

class CIImport(RunModel):
    connection=models.ForeignKey(CIConnection,on_delete=models.PROTECT,related_name='imports')
    pipeline=models.OneToOneField('workflow.PipelineRun',on_delete=models.PROTECT,related_name='ci_import')
    remote_run_id=models.PositiveBigIntegerField()
    remote_attempt=models.PositiveIntegerField()
    receipt=models.JSONField()
    sha256=models.CharField(max_length=64,validators=[SHA256])

    class Meta:
        constraints=[models.UniqueConstraint(fields=['connection','remote_run_id','remote_attempt'],name='ci_attempt_once')]

    def clean(self):
        payload_check(self.receipt)
        expected={'remote_run_id':self.remote_run_id,'remote_attempt':self.remote_attempt,
                  'repository':self.connection.remote_name}
        manifest=self.pipeline.manifest_snapshot
        if (self.pipeline.repository_id!=self.connection.repository_id or
            self.pipeline.mode!='OBSERVED_IMPORT' or
            any(manifest.get(k)!=v for k,v in expected.items()) or
            self.receipt.get('run_id')!=self.remote_run_id or
            self.receipt.get('run_attempt')!=self.remote_attempt or
            self.receipt.get('repository')!=self.connection.remote_name or
            self.receipt.get('commit_sha')!=self.pipeline.commit.sha or
            hashlib.sha256(encoded(self.receipt)).hexdigest()!=self.sha256 or
            self.remote_run_id<1 or self.remote_attempt<1):
            raise ValidationError('invalid_ci_receipt')
