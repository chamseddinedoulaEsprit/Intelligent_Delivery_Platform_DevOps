"""Django side of the browser test (portal venv): session creation and a visible, reversible change."""
import json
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
elif command == 'agent-plan':
    # Same path as a CI import: a failed simulation run, then a plan that waits for the human authorization.
    import time
    import uuid
    from delivery.services.workspace import new_pipeline, queue_pipeline
    from supervisor.auto_trigger import FAILED_QUESTION
    from supervisor.orchestrator import run_agentic
    from workflow.models import Repository
    from workflow.pipeline_models import PipelineRun
    repo = Repository.objects.get(name='simulation-demo', project__owner_user=user)
    commit = next(c for c in repo.commits.all() if c.message.splitlines()[0].strip() == 'broken')
    run = new_pipeline(user, repo.pk, commit.pk, uuid.uuid4())
    queue_pipeline(user, run.pk)                       # executed by the running delivery_worker
    end = time.monotonic() + 240
    while PipelineRun.objects.get(pk=run.pk).status not in ('FAILED', 'SUCCEEDED', 'CANCELLED') and time.monotonic() < end:
        time.sleep(2)
    inv = run_agentic(user, {}, run.pk, FAILED_QUESTION, uuid.uuid4(), delegate=False, trigger='auto_import')
    print(run.pk, PipelineRun.objects.get(pk=run.pk).status, inv.pk)
elif command == 'agent-state':
    from supervisor.models import Investigation
    inv = Investigation.objects.get(pk=sys.argv[2], requested_by=user)
    agentic = inv.summary.get('agentic_orchestrator') or {}
    final = agentic.get('final') or {}
    steps = list(inv.steps.exclude(analyzer='').values_list('analyzer', 'status'))
    print(json.dumps({'status': inv.status, 'finished': bool(agentic.get('finished')), 'final': bool(final.get('text')),
                      'authorizes_execution': final.get('authorizes_execution', False), 'steps': steps}))
elif command == 'rename':
    project = Project.objects.filter(owner_user=user).order_by('name', 'pk').first()   # first row of the first page
    base = project.name.removesuffix(' · mis à jour en direct')
    project.name = base + (' · mis à jour en direct' if sys.argv[2] == 'on' else '')
    project.save()
    print(project.pk, project.name)
