"""Django side of the browser test (portal venv): session creation and a visible, reversible change."""
import os
import sys
from pathlib import Path

ROOT = Path(r'C:\Users\chams\OneDrive\Bureau\projetPIDEV\Intelligent_Delivery_Platform_DevOps')
PORTAL = ROOT / 'artifacts/adsp-prototype-validation-final/demo/devops_portal'
sys.path[:0] = [str(ROOT), str(PORTAL)]
os.environ['DJANGO_SETTINGS_MODULE'] = 'portal.demo_settings'
import django  # noqa: E402
django.setup()
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY, get_user_model  # noqa: E402
from django.contrib.sessions.backends.db import SessionStore  # noqa: E402
from workflow.models import Project  # noqa: E402

user = get_user_model().objects.get(username='isolated-ci-owner')
command = sys.argv[1]
if command == 'session':
    store = SessionStore()
    store[SESSION_KEY] = str(user.pk)
    store[BACKEND_SESSION_KEY] = 'django.contrib.auth.backends.ModelBackend'
    store[HASH_SESSION_KEY] = user.get_session_auth_hash()
    store.create()
    Path(sys.argv[2]).write_text(store.session_key)   # kept in a file, never printed
elif command == 'latest':
    from supervisor.models import Investigation
    from workflow.pipeline_models import PipelineRun
    run = PipelineRun.objects.filter(repository__project__owner_user=user).order_by('-created_at').first()
    inv = Investigation.objects.filter(requested_by=user).order_by('-created_at').first()
    print(run.pk, inv.pk if inv else '')
elif command == 'rename':
    project = Project.objects.filter(owner_user=user).order_by('name', 'pk').first()   # first row of the first page
    base = project.name.removesuffix(' · mis à jour en direct')
    project.name = base + (' · mis à jour en direct' if sys.argv[2] == 'on' else '')
    project.save()
    print(project.pk, project.name)
