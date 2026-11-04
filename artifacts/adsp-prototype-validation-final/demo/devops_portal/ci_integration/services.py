"""Explicit user-scoped import, no CI mutation, runner, backend or model calls."""
import hashlib
import re
import uuid
from datetime import datetime, timedelta
from django.db import transaction, IntegrityError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from console.identity import require_user
from workflow.models import Repository, Commit, PipelineRun, JobRun
from workflow.services.git_reader import GitReader, GitReadError
from workflow.services.portal import PortalInputError
from django.core.exceptions import ValidationError
from .log_windows import decisive_windows, LIMIT as LOG_WINDOW_LIMIT
from .hybrid_excerpt import rank_decisive
from workflow.services.portal import require_public_content
from delivery.models import encoded
from delivery.services.evidence import put, emit
from delivery.services.provenance import envelope
from delivery.services.dispatch import refresh_plan
from .client import GitHub, CIError, require, positive, repository_name, stamp
from .models import CIConnection, CIImport

def owned_repo(user,pk):
    require_user(user)
    return get_object_or_404(Repository,pk=pk,project__owner_user=user,
        project__owner_key__isnull=True,project__archived=False,
        kind='REAL',registration_status='VALID')

def connection_for(user,pk):
    require_user(user)
    return get_object_or_404(CIConnection,pk=pk,repository__project__owner_user=user,
        repository__project__owner_key__isnull=True,repository__project__archived=False,
        repository__registration_status='VALID',repository__kind='REAL')

def bind(user,repository_id,name,*,client=None):
    repo=owned_repo(user,repository_id)
    name=repository_name(name)
    old=CIConnection.objects.filter(repository=repo).first()
    if old:
        require(old.remote_name==name,'connection_conflict')
        return old
    GitReader(repo.pk,project_id=repo.project_id).resolve_branch()
    remote=(client or GitHub(name)).get('')
    require(remote.get('private') is False and repository_name(remote.get('full_name'))==name,'repository_mismatch')
    with transaction.atomic():
        row,created=CIConnection.objects.get_or_create(repository=repo,
            defaults={'remote_name':name,'remote_repository_id':positive(remote.get('id'))})
        require(row.remote_name==name and row.remote_repository_id==remote['id'],'connection_conflict')
    return row

PIPELINE_STATUS={'success':'SUCCEEDED','failure':'FAILED','cancelled':'CANCELLED','timed_out':'FAILED',
    'neutral':'COMPLETED_WITH_ERRORS','skipped':'COMPLETED_WITH_ERRORS','action_required':'COMPLETED_WITH_ERRORS',
    'startup_failure':'FAILED','stale':'COMPLETED_WITH_ERRORS'}
JOB_STATUS={**PIPELINE_STATUS,'timed_out':'TIMED_OUT','neutral':'SKIPPED','skipped':'SKIPPED',
    'action_required':'FAILED','stale':'FAILED'}

LOG_TIMESTAMP = re.compile(r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z[ \t]+')


def explicit_observations(log, candidates, observed_at):
    """Convert only generic syntax rules to bounded, exact source-line suggestions."""
    lines = log.splitlines()
    observations, seen = [], set()
    for candidate in candidates:
        source = candidate.get('source')
        line_number = candidate.get('start_line')
        if source not in ('generic_rule', 'generic_traceback') or type(line_number) is not int:
            continue
        if candidate.get('end_line') != line_number or not 1 <= line_number <= len(lines) or line_number in seen:
            continue
        statement = LOG_TIMESTAMP.sub('', lines[line_number - 1])
        if not statement or len(statement) > 300:
            continue  # Keep an exact line; never truncate it into a different assertion.
        seen.add(line_number)
        observations.append({'id':f'log-line-{line_number}', 'statement':statement,
            'available_at':observed_at.isoformat(), 'source_line':line_number, 'rule':source})
        if len(observations) == 3:
            break
    return observations

def import_attempt(user,connection_id,run_id,attempt,*,client=None):
    link=connection_for(user,connection_id)
    positive(run_id);positive(attempt)
    old=CIImport.objects.filter(connection=link,remote_run_id=run_id,remote_attempt=attempt).first()
    if old: return old
    api=client or GitHub(link.remote_name)
    data=api.collect(run_id,attempt)
    # GitHub already masks secrets as '***'; apply the portal redaction once so these
    # masked lines do not reject the whole import. Unmasked secrets are still refused below.
    from console.authorization import safe_payload
    redacted=[k for k,v in data['logs'].items() if safe_payload(v)!=v]
    data['logs']={k:safe_payload(v) for k,v in data['logs'].items()}
    require(data['repository_id']==link.remote_repository_id and data['repository']==link.remote_name,'repository_mismatch')
    require(data['run_id']==run_id and data['attempt']==attempt,'attempt_mismatch')
    require_public_content([data['logs'],data['reports'],data['issues'],data['trace']],
        sensitive_values=api.sensitive_values)
    repo=link.repository
    snapshot=GitReader(repo.pk,project_id=repo.project_id).read_commit(data['commit_sha'])
    require_public_content(snapshot)
    observed=timezone.now()
    meta={'provider':'github_actions','repository':link.remote_name,'remote_run_id':run_id,
          'remote_attempt':attempt,'workflow_id':data['workflow_id']}
    fingerprint=hashlib.sha256(encoded([str(link.pk),meta,data['commit_sha']])).hexdigest()
    key=uuid.uuid5(uuid.NAMESPACE_URL,'idp-ci:'+str(link.pk)+':'+str(run_id)+':'+str(attempt))
    # No overwrites: an identity race rolls back the complete transaction.
    try:
        with transaction.atomic():
            connection_for(user,connection_id)  # Recheck rights after network/Git reads.
            previous=CIImport.objects.filter(connection=link,remote_run_id=run_id,remote_attempt=attempt).first()
            if previous:return previous
            values=dict(snapshot);sha=values.pop('sha')
            for field in ('authored_at','committed_at'):values[field]=datetime.fromisoformat(values[field])
            commit,created=Commit.objects.get_or_create(repository=repo,sha=sha,defaults=values)
            require(commit.metadata_sha256==snapshot['metadata_sha256'],'commit_snapshot_conflict')
            pipeline=PipelineRun.objects.create(repository=repo,commit=commit,mode='OBSERVED_IMPORT',
                trigger='MANUAL',request_key=key,request_fingerprint=fingerprint,
                manifest_snapshot=meta,manifest_sha256=hashlib.sha256(encoded(meta)).hexdigest(),
                status=PIPELINE_STATUS[data['conclusion']],started_at=stamp(data['started_at']),
                finished_at=stamp(data['finished_at']))
            def evidence(kind,payload,job=None,producer='github_actions_public_v1',reference=None):
                wrapped=envelope(pipeline,kind,payload,origin='USER_IMPORT',producer=producer,
                    observed_at=observed,job=job)
                wrapped['_evidence']['source']['reference']=(reference or
                    f'https://github.com/{link.remote_name}/actions/runs/{run_id}/attempts/{attempt}')[:240]
                return put(pipeline,kind,wrapped,producer=producer,origin='USER_IMPORT',
                    observed_at=observed,job=job)
            jobs=[];statistics={}
            for raw in data['jobs']:
                jid=positive(raw['id']);jobkey='gha-'+str(jid)
                begin=stamp(raw['started_at']) if raw.get('started_at') else None
                end=stamp(raw['completed_at']) if raw.get('completed_at') else None
                if raw['conclusion'] in ('skipped','neutral') and begin and end and begin>end:
                    begin=end  # Never ran: zero duration, as GitHub reports for most skipped jobs.
                duration=round((end-begin).total_seconds()*1000) if begin and end else None
                text=data['logs'].get(str(jid),'')
                job=JobRun.objects.create(pipeline_run=pipeline,job_key=jobkey,stage='OBSERVE',
                    command_id='',status=JOB_STATUS[raw['conclusion']],started_at=begin,finished_at=end,
                    duration_ms=duration,exit_code=None,
                    stdout=text if len(text.encode('utf-8'))<=60000 else '[début tronqué ; log complet dans la preuve JOB_LOG]\n'+text.encode('utf-8')[-60000:].decode('utf-8','ignore'),
                    skip_reason='remote_'+raw['conclusion'] if raw['conclusion'] in ('skipped','neutral') else '')
                jobs.append({'job_key':jobkey,'remote_id':jid,'name':raw['name'],
                    'conclusion':raw['conclusion'],'duration_source':'remote_timestamps',
                    'exit_code':'not_provided','dependencies':'unknown'})
                if text:
                    source_log=evidence('JOB_LOG',{'log':text,'job_context':{
                        'commit_sha':sha,'job_key':jobkey,'attempt':1,'exit_code':None,
                        'remote_run_attempt':attempt,'remote_job_id':jid}},job)
                    if job.status in ('FAILED','TIMED_OUT'):
                        try:
                            with transaction.atomic():  # Savepoint: suggestions cannot break the CI import.
                                candidates=rank_decisive(text)
                                observations=explicit_observations(text,candidates,source_log.observed_at)
                                if observations:
                                    # Derived only from the stored JOB_LOG: retain its original observation time.
                                    evidence('OBSERVATIONS',{'observations':observations,
                                        'decision_at':source_log.observed_at.isoformat()},job,
                                        producer='hybrid_decisive_lines_v1_0_1',
                                        reference=(f'job={jid};run={run_id};attempt={attempt};sha={sha};'
                                            f'job_log_sha256={source_log.sha256}'))
                        except Exception:
                            pass  # Missing derived evidence leaves 2.02 WAITING_DATA.
                    if len(text)>LOG_WINDOW_LIMIT:
                        # Derived, labelled excerpt for the 12 000-char analysis limit; created after the
                        # full log so analyses select it, while the full JOB_LOG stays stored.
                        excerpt,info=decisive_windows(text)
                        if excerpt:
                            evidence('JOB_LOG',{'log':excerpt,'job_context':{
                                'commit_sha':sha,'job_key':jobkey,'attempt':1,'exit_code':None,
                                'remote_run_attempt':attempt,'remote_job_id':jid}},job,
                                producer='decisive_log_windows_v1',
                                reference=(f'Windows around failure markers: {info["selected_lines"]} of '
                                    f'{info["source_lines"]} lines of the JOB_LOG of job {jid}, run {run_id}, '
                                    f'attempt {attempt}, commit {sha}'))
                if str(jid) in data['reports']:
                    evidence('CI_TEST_REPORT',{'cases':data['reports'][str(jid)],'source_job_id':jid,'commit_sha':sha},job)
                    emit(pipeline,'tests_completed','tests:'+str(jid),job)
                if duration is not None:
                    statistics[jobkey]={'duration_s':duration/1000,'samples':1}
                if job.status in ('FAILED','TIMED_OUT'):
                    emit(pipeline,'job_failed','job_failed:'+str(jid),job)
            if commit.parent_shas:
                # Observed change of this commit, read from the local clone (never executed). Needed by the
                # 2.02 rule linking a failing traceback to a changed function. Unreadable → no evidence.
                try:
                    reader=GitReader(repo.pk,project_id=repo.project_id)
                    diff_text=reader.read_diff(commit.parent_shas[0],sha,max_bytes=131072)
                    diff_text=diff_text.decode('utf-8') if isinstance(diff_text,bytes) else diff_text
                    require_public_content(diff_text)
                    with transaction.atomic():
                        evidence('GIT_DIFF',{'base':commit.parent_shas[0],'head':sha,'diff':diff_text},
                            producer='git_reader_diff_v1',reference=f'git {commit.parent_shas[0]}..{sha}')
                except (GitReadError,UnicodeError,PortalInputError,ValidationError,ValueError):
                    pass
            if data.get('workflow_path'):
                # Observed workflow definition read from the exact commit with the local Git reader
                # (never executed). Absent or unreadable file -> no evidence, analysis stays WAITING_DATA.
                try:
                    raw_yaml=GitReader(repo.pk,project_id=repo.project_id).read_file(sha,data['workflow_path'])
                    yaml_text=raw_yaml.decode('utf-8')
                    require_public_content(yaml_text)
                    with transaction.atomic():  # Savepoint: a refused definition never breaks the import.
                        evidence('WORKFLOW_DEFINITION',{'workflow_yaml':yaml_text},producer='git_reader_workflow_v1',
                            reference=f"git {sha}:{data['workflow_path']} (definition of workflow {data['workflow_id']})")
                except (GitReadError,UnicodeError,PortalInputError,ValidationError):
                    pass
            if statistics:
                evidence('JOB_TIMINGS',{'duration_statistics':statistics,
                    'metadata':{'commit_sha':sha,'low_confidence':True,'source':'remote_timestamps',
                        'dependencies':'unknown','remote_run_attempt':attempt}})
            # Only conclusive success/failure/cancellation have the historical contract's vocabulary.
            if data['conclusion'] in ('success','failure','cancelled','timed_out','startup_failure'):
                finish=pipeline.finished_at
                evidence('PIPELINE_HISTORY',{'runs':[{'id':str(pipeline.pk),
                    'pipeline_type':'github_workflow_'+str(data['workflow_id']),
                    'status':{'success':'success','cancelled':'cancelled'}.get(data['conclusion'],'failed'),
                    'duration_min':(finish-pipeline.started_at).total_seconds()/60,
                    'finished_at':finish.isoformat(),'available_at':observed.isoformat()}],
                    'period_start':pipeline.started_at.isoformat(),
                    'period_end':min(finish+timedelta(microseconds=1),observed).isoformat(),
                    'decision_at':observed.isoformat()})
            emit(pipeline,'pipeline_completed','pipeline_completed')
            report={'provider':'github_actions','repository':link.remote_name,
                'run_id':run_id,'run_attempt':attempt,'commit_sha':sha,'conclusion':data['conclusion'],
                'collected_at':observed.isoformat(),'jobs':jobs,'issues':data['issues'],
                'source_responses':data['trace'],'synthetic':False,
                'limitations':['Public API observation; not independent attestation.',
                    'Repository binding declared by owner; exact Git commit verified locally.',
                    'Missing logs/reports remain absent; no inferred exit codes or dependencies.',
                    'One completed attempt, not complete pipeline history.']
                    +(['Values already masked by GitHub (***) normalized by portal redaction in job logs: '+', '.join(redacted)] if redacted else [])}
            result=CIImport.objects.create(connection=link,pipeline=pipeline,remote_run_id=run_id,
                remote_attempt=attempt,receipt=report,sha256=hashlib.sha256(encoded(report)).hexdigest())
            refresh_plan(user,pipeline.pk)  # Planning only; no submission.
            return result
    except IntegrityError:
        result=CIImport.objects.filter(connection=link,remote_run_id=run_id,remote_attempt=attempt).first()
        if result:return result
        raise CIError('import_conflict') from None
