import uuid
from django.db import models

class WorkflowRun(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.CharField(max_length=64)
    created = models.DateTimeField(auto_now_add=True)
    stage = models.CharField(max_length=24)
    mode = models.CharField(max_length=16)
    intent = models.TextField()
    inputs = models.JSONField(default=dict)
    plan = models.JSONField(default=dict)
    results = models.JSONField(default=dict)
    state = models.CharField(max_length=24, default='planned')
