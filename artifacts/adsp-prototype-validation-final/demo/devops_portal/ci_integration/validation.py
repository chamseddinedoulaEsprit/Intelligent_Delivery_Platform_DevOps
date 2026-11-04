"""Separate observed snapshots from locally executable manifests."""
from django.core.exceptions import ValidationError
from django.utils import timezone
from workflow.services.portal import require_public_content
from delivery.models import encoded
import hashlib

def require(value):
    if not value:
        raise ValidationError('invalid_observed_snapshot')

def observed_pipeline(run):
    m=run.manifest_snapshot
    require(set(m)=={'provider','repository','remote_run_id','remote_attempt','workflow_id'})
    require(run.repository.kind=='REAL' and run.repository.registration_status=='VALID')
    require(run.commit.repository_id==run.repository_id and not run.repository.project.archived)
    require(run.manifest_artifact is None and not run.cancel_requested)
    require(run.trigger=='MANUAL' and run.rerun_of_id is None)
    require(all(type(m[k]) is int and m[k]>0 for k in ('remote_run_id','remote_attempt','workflow_id')))
    require(isinstance(m['repository'],str))
    require(run.manifest_sha256==hashlib.sha256(encoded(m)).hexdigest())
    require(run.status in ('SUCCEEDED','FAILED','COMPLETED_WITH_ERRORS','CANCELLED'))
    require(run.started_at and run.finished_at and
            not timezone.is_naive(run.started_at) and not timezone.is_naive(run.finished_at)
            and run.commit.committed_at<=run.started_at<=run.finished_at<=timezone.now())
    require_public_content([m,run.failure_summary])

def observed_job(job):
    import re
    require(re.fullmatch(r'gha-[1-9][0-9]{0,19}',job.job_key))
    require(job.stage=='OBSERVE' and job.command_id=='' and job.execution_context=={})
    require(job.attempt==1 and job.max_attempts==1 and job.timeout_s==5)
    require(job.exit_code is None and not job.stderr and not job.output_truncated)
    require(job.status in ('SUCCEEDED','FAILED','SKIPPED','TIMED_OUT','CANCELLED'))
    require(not job.started_at or (not timezone.is_naive(job.started_at) and job.started_at<=timezone.now()))
    require(not job.finished_at or (not timezone.is_naive(job.finished_at) and job.finished_at<=timezone.now()))
    if job.started_at and job.finished_at:
        require(job.started_at<=job.finished_at)
        require(job.duration_ms==round((job.finished_at-job.started_at).total_seconds()*1000))
    else:
        require(job.duration_ms is None)
    require(len(job.stdout.encode())<=65536)
    require_public_content([job.stdout,job.skip_reason,job.error_summary])
