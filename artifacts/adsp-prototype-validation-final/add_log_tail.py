"""Add a labelled, bounded tail of a failed job's real log so 1.01 fits the 8005 limit (12 000 chars).
The full original JOB_LOG stays stored and unchanged. Usage: python -B add_log_tail.py <pipeline_id> <remote_job_id>"""
import os,sys
from datetime import timedelta
from launch import ROOT,PORTAL
sys.path[:0]=[str(PORTAL),str(ROOT)]
os.environ['DJANGO_SETTINGS_MODULE']='portal.demo_settings'
import django
django.setup()
from django.utils import timezone
from django.contrib.auth import get_user_model
from workflow.models import PipelineRun
from delivery.models import Artifact,AnalysisRun
from delivery.services.evidence import put,emit
from delivery.services.provenance import envelope
from delivery.services.dispatch import refresh_plan

LIMIT=12000
pid,jid=sys.argv[1],sys.argv[2]
user=get_user_model().objects.get(username='isolated-ci-owner')
run=PipelineRun.objects.get(pk=pid,repository__project__owner_user=user)
job=run.jobs.get(job_key='gha-'+jid)
source=Artifact.objects.filter(pipeline=run,job=job,kind='JOB_LOG',producer='github_actions_public_v1').earliest('created_at')
full=source.payload['log']
tail=full[-LIMIT:]
tail=tail[tail.find('\n')+1:] if len(full)>LIMIT and '\n' in tail else tail  # start on a whole line
context={k:v for k,v in source.payload['job_context'].items()}
now=timezone.now()-timedelta(seconds=2);producer='bounded_log_tail_v1'
wrapped=envelope(run,'JOB_LOG',{'log':tail,'job_context':context},origin='USER_IMPORT',producer=producer,observed_at=now,job=job)
wrapped['_evidence']['source']['reference']=(f'Last {len(tail)} of {len(full)} chars of JOB_LOG {source.pk} '
    f'(sha256 {source.sha256[:12]}); 8005 failure-excerpt input limit {LIMIT}')
item=put(run,'JOB_LOG',wrapped,producer=producer,origin='USER_IMPORT',observed_at=now,job=job)
emit(run,'job_failed','job_failed:'+jid+':log-tail',job)
refresh_plan(user,run.pk)
print('tail evidence',item.pk,len(tail),'chars of',len(full))
for a in AnalysisRun.objects.filter(event__pipeline=run,analyzer='1.01').order_by('created_at'):
    print('1.01',a.event.event_key,a.status,a.pk)
