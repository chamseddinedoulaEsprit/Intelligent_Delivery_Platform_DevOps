"""Real public API and Git data; database, repository and users are isolated."""
import json, os, subprocess, sys, time
from pathlib import Path
from datetime import datetime, timezone
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
P=OUT/'proposed/devops_portal'
sys.path[:0]=[str(P),str(ROOT)]
os.environ['PORTAL_SECRET_KEY']='phase3-isolated-live-check-only'
folder=OUT/'live-check'
folder.mkdir(exist_ok=True)
from django.conf import settings
import portal.settings as config
values={k:getattr(config,k) for k in dir(config) if k.isupper()}
values['DATABASES']={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':folder/'isolated.sqlite3'}}
values['WORKFLOW_ALLOWED_REPOSITORY_ROOTS']=(folder,)
values['RUNTIME']=folder
settings.configure(**values)
import django
django.setup()
from django.core.management import call_command
from ci_integration.client import GitHub
from ci_integration.services import bind, import_attempt
from ci_integration.models import CIImport
from django.contrib.auth import get_user_model
from workflow.services.projects import create_project
from workflow.services.git_reader import register_repository
from delivery.services.dispatch import capabilities
from supervisor.services import start
from console.models import WorkflowRun
from delivery.models import ExecutionTicket
from django.test import Client
import uuid
from unittest.mock import patch

def main():
    resume='--resume' in sys.argv
    assert resume or not (folder/'isolated.sqlite3').exists(),'Do not overwrite live-check evidence'
    repository=folder/'public-repository'
    env={k:os.environ[k] for k in ('SystemRoot','WINDIR','PATH','PATHEXT','TEMP','TMP') if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_TERMINAL_PROMPT='0',
               GIT_ATTR_NOSYSTEM='1',GIT_NO_REPLACE_OBJECTS='1')
    # Controlled preparation only; never part of the portal connector.
    commands=[
        ['git','-c','http.sslBackend=openssl','-c','credential.helper=','-c','core.hooksPath='+os.devnull,'-c','core.fsmonitor=false','-c','protocol.file.allow=never',
         'clone','--no-checkout','--','https://github.com/actions/hello-world-javascript-action.git',str(repository)],
        ['git','-C',str(repository),'-c','http.sslBackend=openssl','-c','credential.helper=','-c','core.hooksPath='+os.devnull,'-c','core.fsmonitor=false',
         '-c','protocol.file.allow=never','fetch','--no-tags','origin','bac7286622589a3ef9f1be674c72890339d35a94']]
    if not resume:
        with (OUT/'live-git-preparation.log').open('wb') as log:
            for command in commands:
                result=subprocess.run(command,env=env,shell=False,stdout=log,stderr=subprocess.STDOUT,timeout=180)
                assert result.returncode==0,'Git preparation unavailable'
        with (OUT/'live-migrations.log').open('w',encoding='utf-8') as log:
            call_command('migrate',interactive=False,stdout=log)
        a=get_user_model().objects.create_user(username='isolated-ci-owner')
        b=get_user_model().objects.create_user(username='isolated-other-owner')
        project=create_project(a,name='Public GitHub CI pilot',slug='public-ci-pilot')
        repo=register_repository(project=project,name='hello-world-javascript-action',path=repository,kind='REAL',default_branch='main')
    else:
        a=get_user_model().objects.get(username='isolated-ci-owner')
        b=get_user_model().objects.get(username='isolated-other-owner')
        from workflow.models import Repository
        repo=Repository.objects.get(project__owner_user=a)
    began=time.monotonic()
    with patch('console.services.Backend.request',side_effect=AssertionError('No backend call')):
        link=bind(a,repo.pk,'actions/hello-world-javascript-action')
        row=import_attempt(a,link.pk,24355267857,1)
        again=import_attempt(a,link.pk,24355267857,1)
        assert again.pk==row.pk and CIImport.objects.count()==1
        caps=capabilities(a,row.pipeline_id)
        from supervisor.models import Investigation
        inv=Investigation.objects.filter(pipeline_id=row.pipeline_id,requested_by=a,goal='failed_pipeline').first() or start(a,row.pipeline_id,uuid.uuid4())
        if not inv.summary.get('collection'):
            inv=start(a,row.pipeline_id,uuid.uuid4())
        delivery_inv=Investigation.objects.filter(pipeline_id=row.pipeline_id,requested_by=a,goal='delivery').first() or start(a,row.pipeline_id,uuid.uuid4(),goal='delivery')
        assert delivery_inv.steps.filter(analyzer='4.04').exists()
        assert not WorkflowRun.objects.exists() and not ExecutionTicket.objects.exists()
        c=Client(HTTP_HOST='localhost');c.force_login(a)
        assert c.get('/ci/').status_code==200
        pipeline_page=c.get(f'/workspace/pipelines/{row.pipeline_id}/')
        assert pipeline_page.status_code==200
        assert 'Prérequis : inconnus' in pipeline_page.content.decode()
        assert 'non fourni par la CI' in pipeline_page.content.decode()
        assert c.get(f'/investigations/{inv.pk}/').status_code==200
        c.force_login(b)
        assert c.get(f'/workspace/pipelines/{row.pipeline_id}/').status_code==404
    report={'source':'real public GitHub Actions API + full local Git clone, no repository code executed',
        'remote_repository':link.remote_name,'remote_run_id':row.remote_run_id,'remote_attempt':row.remote_attempt,
        'commit':row.pipeline.commit.sha,'status':row.pipeline.status,'jobs':row.receipt['jobs'],
        'issues':row.receipt['issues'],'source_responses':row.receipt['source_responses'],
        'evidence':[{'kind':x.kind,'sha256':x.sha256,'origin':x.origin} for x in row.pipeline.evidence.all()],
        'capabilities':[{'analyzer':x['analyzer'],'admissible':x['admissible'],'reasons':[r['code'] for r in x['reasons']]} for x in caps],
        'supervisor_status':inv.status,'supervisor_summary':inv.summary,
        'delivery_investigation_status':delivery_inv.status,
        'delivery_analysis_steps':list(delivery_inv.steps.exclude(analyzer='').values('analyzer','status')),
        'same_import_on_replay':True,'other_owner_404':True,
        'backend_calls':0,'execution_tickets':0,'verification_duration_seconds':round(time.monotonic()-began,3),
        'resumed_after_test_client_host_correction':resume,
        'database':'live-check/isolated.sqlite3','live_portal_modified':False}
    (OUT/'live-import-result.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('status','jobs','issues','supervisor_status','verification_duration_seconds')}))

if __name__=='__main__':main()
