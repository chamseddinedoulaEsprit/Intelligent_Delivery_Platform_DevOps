"""Explicit opt-in for phase 1A checks. Never migrates the application database."""
from portal.settings import *

if 'workflow.apps.WorkflowConfig' not in INSTALLED_APPS:
    INSTALLED_APPS = [*INSTALLED_APPS, 'workflow.apps.WorkflowConfig']
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
WORKFLOW_ALLOWED_REPOSITORY_ROOTS = ()
