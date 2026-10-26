"""Read-only admissibility and metadata. Imported assertions are never attestations."""
from copy import deepcopy
import hashlib
from django.core.exceptions import ValidationError
from django.utils import timezone
from delivery.models import encoded, payload_check
from delivery.evidence_contracts import (ContractError, require, reason, timestamp,
    validate_data, validate_envelope)
from workflow.services.pipelines import owned_pipeline

CALCULATED = {'GIT_DIFF_STATS','JOB_TIMINGS','PIPELINE_HISTORY','METRIC_SERIES','WORKFLOW_DEFINITION','PIPELINE_MANIFEST'}
LOCAL_PRODUCERS = {'pipeline_manifest','manifest_adapter','secure_git_reader','secure_diff_and_prior_runs',
    'bounded_pipeline_runner','bounded_pipeline_runner_v2','same_repo_mode_manifest_history_v2','same_execution_shape_history_v2'}


def envelope(run, kind, payload, *, origin, producer, observed_at, job=None, collected_at=None):
    """Internal collector only. Client metadata is never replaced by this helper."""
    collected_at=collected_at or timezone.now()
    data=deepcopy(payload)
    data['_evidence']={
        'schema_id':'idp.evidence.'+kind,'schema_version':1,
        'context':{'repository_id':str(run.repository_id),'commit_sha':run.commit.sha,
            'pipeline_id':str(run.pk),'job_id':str(job.pk) if job else None,'attempt':job.attempt if job else None},
        'origin_kind':'SYNTHETIC' if origin=='SYNTHETIC_TEST' else 'CALCULATED' if kind in CALCULATED else 'MEASURED' if origin=='MEASURED_SIMULATION' else 'OBSERVED',
        'original_origin':origin,'synthetic':origin in ('MEASURED_SIMULATION','SYNTHETIC_TEST'),
        'source':{'producer':producer,'reference':str(job.pk if job else run.pk),
            'attestation':'local_record' if origin=='MEASURED_SIMULATION' else 'user_claim'},
        'observed_at':observed_at.isoformat(),'available_at':observed_at.isoformat(),
        'collected_at':collected_at.isoformat(),
    }
    return data


def job_log_matches(item, run, job):
    p=item.payload
    require(job is not None,'WRONG_JOB')
    expected=job.stdout+('\n' if job.stdout and job.stderr else '')+job.stderr
    require(p.get('log')==expected,'PROVENANCE_INSUFFICIENT')
    ctx=p.get('job_context',{})
    require(ctx.get('job_key')==job.job_key,'WRONG_JOB')
    require(ctx.get('attempt')==job.attempt,'WRONG_ATTEMPT')
    require(ctx.get('commit_sha')==run.commit.sha,'WRONG_COMMIT')
    require(ctx.get('exit_code')==job.exit_code,'PROVENANCE_INSUFFICIENT')
    require(item.observed_at==job.finished_at,'TEMPORAL_INVALID')


def measured_matches(item,run,job):
    """Compare local measurements with their persisted records, not with a label."""
    p=item.payload
    if item.kind=='JOB_LOG': job_log_matches(item,run,job)
    elif item.kind=='OBSERVATIONS':
        require(job is not None,'WRONG_JOB')
        expected='Job '+job.job_key+' : '+job.status+'; exit_code='+str(job.exit_code)+'.'
        for r in p['observations']:
            if r.get('stream') in ('stdout','stderr'):
                require(getattr(job,r['stream']).startswith(r['statement']),'PROVENANCE_INSUFFICIENT')
            else: require(r['statement']==expected,'PROVENANCE_INSUFFICIENT')
    elif item.kind=='JOB_TIMINGS':
        latest={j.job_key:j for j in run.jobs.order_by('job_key','attempt')}
        require(set(p['duration_statistics'])==set(latest),'PROVENANCE_INSUFFICIENT')
        for key,j in latest.items():
            require(j.duration_ms is not None and p['duration_statistics'][key]['duration_s']==j.duration_ms/1000,'PROVENANCE_INSUFFICIENT')
    elif item.kind=='PIPELINE_MANIFEST':
        require({k:v for k,v in p.items() if k!='_evidence'}==run.manifest_snapshot,'PROVENANCE_INSUFFICIENT')
    elif item.kind=='WORKFLOW_DEFINITION':
        lines=['jobs:']
        for j in run.manifest_snapshot['jobs']:
            lines.extend(['  '+j['job_key']+':','    needs: ['+', '.join(j['needs'])+']'])
        require(p['workflow_yaml']=='\n'.join(lines)+'\n','PROVENANCE_INSUFFICIENT')
    elif item.kind=='PIPELINE_HISTORY':
        from workflow.models import PipelineRun
        for r in p['runs']:
            old=PipelineRun.objects.filter(pk=r['id'],repository_id=run.repository_id,
                mode=run.mode,manifest_sha256=run.manifest_sha256).first()
            require(old is not None and old.started_at is not None and old.finished_at is not None,'PROVENANCE_INSUFFICIENT')
            expected={'SUCCEEDED':'success','CANCELLED':'cancelled'}.get(old.status,'failed')
            require(r['status']==expected and timestamp(r['finished_at'])==old.finished_at and
                r['duration_min']==(old.finished_at-old.started_at).total_seconds()/60,'PROVENANCE_INSUFFICIENT')
    elif item.kind=='METRIC_SERIES':
        require(run.started_at is not None and run.finished_at is not None,'PROVENANCE_INSUFFICIENT')
        require(p['observed_value']==(run.finished_at-run.started_at).total_seconds(),'PROVENANCE_INSUFFICIENT')
        require(all(timestamp(r['available_at'])<run.started_at for r in p['history']),'TEMPORAL_INVALID')


def inspect_artifact(item, run, *, expected_job=None, analyzer=None, now=None):
    """Internal service; caller must establish ownership before querying records."""
    now=now or timezone.now()
    result={'artifact_id':str(item.pk),'artifact_type':item.kind,'admissible':False,
        'original_origin':item.origin,'trust':'user_assertion','reasons':[],'warnings':[],
        'schema_version':None}
    try:
        payload_check(item.payload)
        require(hashlib.sha256(encoded(item.payload)).hexdigest()==item.sha256,'HASH_MISMATCH')
        require(item.pipeline_id==run.pk,'WRONG_PIPELINE')
        require(run.commit.repository_id==run.repository_id,'WRONG_REPOSITORY')
        job=item.job
        if job: require(job.pipeline_run_id==run.pk,'WRONG_JOB')
        if item.kind in ('JOB_LOG','OBSERVATIONS','TEST_EXECUTIONS','COVERAGE_REPORT') and expected_job:
            require(item.job_id==expected_job.pk,'WRONG_JOB')
            require(job.attempt==expected_job.attempt,'WRONG_ATTEMPT')
        if item.kind=='JOB_LOG':
            require(job is not None,'WRONG_JOB')
            require(item.payload.get('job_context',{}).get('attempt')==job.attempt,'WRONG_ATTEMPT')
            require(item.payload.get('job_context',{}).get('job_key')==job.job_key,'WRONG_JOB')
        require(item.observed_at<=item.created_at<=now,'TEMPORAL_INVALID')
        meta=item.payload.get('_evidence')
        if meta is None:
            # Narrow, explicit compatibility; never mutate or promote legacy evidence.
            require(item.origin=='MEASURED_SIMULATION' and run.mode=='LOCAL_DEMO' and run.repository.kind=='SIMULATION','LEGACY_UNDOCUMENTED')
            require(item.kind in ('JOB_LOG','JOB_TIMINGS','WORKFLOW_DEFINITION','PIPELINE_MANIFEST') and item.producer in LOCAL_PRODUCERS,'LEGACY_UNDOCUMENTED')
            validate_data(item.kind,item.payload,run.commit.sha)
            measured_matches(item,run,job)
            result['warnings'].append('LEGACY_CORROBORATED_LOCAL_RECORD_NOT_EXTERNAL_TRUTH')
            result['schema_version']=0
        else:
            validate_envelope(item.kind,item.payload,run=run,job=job,origin=item.origin,producer=item.producer,
                observed_at=item.observed_at,stored_at=item.created_at,now=now)
            result['schema_version']=1
        if item.origin=='MEASURED_SIMULATION':
            require(item.producer in LOCAL_PRODUCERS,'PROVENANCE_INSUFFICIENT')
            measured_matches(item,run,job)
            result['trust']='local_record_not_independent_attestation'
            result['warnings'].append('SIMULATION_NOT_PRODUCTION')
        else:
            result['warnings'].append('USER_ASSERTION_NOT_INDEPENDENTLY_VERIFIED')
        if item.origin=='SYNTHETIC_TEST': result['warnings'].append('SYNTHETIC_TEST')
        if analyzer=='1.02':
            require(run.started_at is None,'PREDICTION_CLOSED')
            require(item.kind=='GIT_DIFF_STATS' and isinstance(meta,dict),'PROVENANCE_INSUFFICIENT')
            p=item.payload;decision=timestamp(p['decision_at'])
            require(decision==run.created_at and decision<=now,'TEMPORAL_INVALID')
            # Commit fields are immutable facts already present when the run is requested.
            # Only their collection may occur later; historical outcomes must precede decision.
            require(run.commit.committed_at<=decision,'TEMPORAL_INVALID')
            require(item.origin=='MEASURED_SIMULATION' and item.producer=='secure_diff_and_prior_runs','PROVENANCE_INSUFFICIENT')
            from workflow.models import PipelineRun
            for row in p['history']:
                old=PipelineRun.objects.filter(pk=row['id'],repository_id=run.repository_id,mode=run.mode).first()
                require(old is not None and old.pk!=run.pk and old.finished_at is not None,'PROVENANCE_INSUFFICIENT')
                require(old.finished_at<decision and old.status==row['status'] and old.finished_at==timestamp(row['finished_at']),'TEMPORAL_INVALID')
        result['admissible']=True
    except ContractError as exc:
        result['reasons'].append(reason(exc.code,item.kind,str(item.pk),exc.field))
    except (ValidationError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        result['reasons'].append(reason('INVALID',item.kind,str(item.pk)))
    return result


def inspect_evidence(user, run_id, artifact_id, *, analyzer=None, expected_job_id=None):
    """Future registry read interface. No calls to analyzers, Git, models or backend."""
    from django.shortcuts import get_object_or_404
    from delivery.models import Artifact
    run=owned_pipeline(user,run_id)
    item=get_object_or_404(Artifact,pk=artifact_id,pipeline=run)
    job=get_object_or_404(run.jobs,pk=expected_job_id) if expected_job_id else None
    return inspect_artifact(item,run,expected_job=job,analyzer=analyzer)
