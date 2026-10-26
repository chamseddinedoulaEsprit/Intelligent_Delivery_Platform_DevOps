"""Evidence collection from stored measurements and the secure Git reader."""
import hashlib
import re
from datetime import timedelta
from statistics import median
from django.core.exceptions import ValidationError
from django.utils import timezone
from workflow.models import PipelineRun
from workflow.services.git_reader import GitReader, GitReadError
from workflow.services.pipelines import owned_pipeline, PIPELINE_TERMINAL
from workflow.services.portal import require_public_content
from delivery.models import Artifact, WorkflowEvent, encoded, payload_check


def put(run, kind, payload, *, producer, origin, observed_at, job=None):
    from .provenance import envelope
    from delivery.evidence_contracts import validate_envelope, ContractError
    payload_check(payload)
    now = timezone.now()
    if timezone.is_naive(observed_at) or observed_at > now:
        raise ValidationError('invalid_observation_timestamp')
    # Stable semantic identity is calculated before adding the collector timestamp.
    # Never rewrite a previous row or change its original provenance.
    identity = hashlib.sha256(encoded(payload)).hexdigest()
    key = hashlib.sha256(encoded(['evidence-v1', str(run.pk), str(job.pk) if job else None,
        kind, identity, producer, origin, observed_at.isoformat()])).hexdigest()
    old = Artifact.objects.filter(dedup_key=key).first()
    if old:
        return old
    if '_evidence' not in payload and origin == 'MEASURED_SIMULATION':
        payload = envelope(run, kind, payload, origin=origin, producer=producer,
            observed_at=observed_at, job=job, collected_at=now)
    if '_evidence' in payload:
        try:
            validate_envelope(kind, payload, run=run, job=job, origin=origin, producer=producer,
                observed_at=observed_at, stored_at=now, now=now)
        except ContractError as exc:
            # Unknown schemas remain importable for consultation, never admissible.
            if exc.code != 'SCHEMA_UNSUPPORTED':
                raise ValidationError(exc.code) from None
    payload_check(payload)
    digest = hashlib.sha256(encoded(payload)).hexdigest()
    return Artifact.objects.create(pipeline=run, job=job, kind=kind, payload=payload, sha256=digest,
        dedup_key=key, producer=producer, origin=origin, observed_at=observed_at)


def emit(run, kind, key, job=None):
    old = WorkflowEvent.objects.filter(pipeline=run, event_key=key).first()
    return old or WorkflowEvent.objects.create(pipeline=run, job=job, kind=kind, event_key=key)


def collect_commit(user, run_id):
    run = owned_pipeline(user, run_id)
    now = run.created_at
    origin = 'MEASURED_SIMULATION' if run.mode == 'LOCAL_DEMO' else 'USER_IMPORT'
    put(run, 'PIPELINE_MANIFEST', run.manifest_snapshot, producer='pipeline_manifest', origin=origin, observed_at=now)
    emit(run, 'commit_created', 'commit_created')
    # A closed manifest with identifier-only job keys can be rendered as YAML without evaluating tags.
    lines = ['jobs:']
    for job in run.manifest_snapshot.get('jobs', []):
        lines.extend(['  ' + job['job_key'] + ':', '    needs: [' + ', '.join(job['needs']) + ']'])
    put(run, 'WORKFLOW_DEFINITION', {'workflow_yaml': '\n'.join(lines) + '\n'}, producer='manifest_adapter', origin=origin, observed_at=now)
    # Do not predict using future or post-run observations, and do not manufacture a root diff.
    if run.status != 'QUEUED' or not run.commit.parent_shas:
        return
    reader = GitReader(run.repository_id, project_id=run.repository.project_id)
    try:
        diff = reader.read_diff(run.commit.parent_shas[0], run.commit.sha, max_bytes=131072)
        if isinstance(diff, bytes):
            diff = diff.decode('utf-8', errors='strict')
        require_public_content(diff)
    except (GitReadError, UnicodeError, ValueError):
        return  # No substitute diff. The registry reports the absent evidence.
    put(run, 'GIT_DIFF', {'base': run.commit.parent_shas[0], 'head': run.commit.sha, 'diff': diff},
        producer='secure_git_reader', origin=origin, observed_at=now)
    previous = PipelineRun.objects.filter(repository=run.repository, mode=run.mode,
        finished_at__lt=run.created_at, status__in=PIPELINE_TERMINAL).order_by('-finished_at')[:100]
    prior = list(previous)
    payload = {'additions': sum(x.startswith('+') and not x.startswith('+++') for x in diff.splitlines()),
        'deletions': sum(x.startswith('-') and not x.startswith('---') for x in diff.splitlines()),
        'num_parents': len(run.commit.parent_shas), 'is_merge': int(len(run.commit.parent_shas) > 1),
        'message_length': len(run.commit.message), 'trigger_hour': run.created_at.hour,
        'trigger_weekday': run.created_at.weekday(), 'previous_runs': len(prior),
        'previous_failures': sum(x.status in ('FAILED', 'COMPLETED_WITH_ERRORS') for x in prior),
        'decision_at': run.created_at.isoformat(),
        'history': [{'id': str(x.pk), 'status': x.status, 'finished_at': x.finished_at.isoformat(),
                     'available_at': x.finished_at.isoformat()} for x in prior]}
    put(run, 'GIT_DIFF_STATS', payload, producer='secure_diff_and_prior_runs', origin=origin, observed_at=now)


def collect_finished(user, run_id):
    run = owned_pipeline(user, run_id)
    if run.status not in PIPELINE_TERMINAL:
        raise ValidationError('pipeline_not_finished')
    origin = 'MEASURED_SIMULATION' if run.mode == 'LOCAL_DEMO' else 'USER_IMPORT'
    jobs = list(run.jobs.order_by('job_key', 'attempt'))
    latest = {j.job_key: j for j in jobs}
    for job in jobs:
        if job.started_at:
            put(run, 'JOB_LOG', {'log': job.stdout + ('\n' if job.stdout and job.stderr else '') + job.stderr,
                'job_context': {'job_key': job.job_key, 'attempt': job.attempt, 'exit_code': job.exit_code,
                                'commit_sha': run.commit.sha, 'output_truncated': job.output_truncated}},
                job=job, producer='bounded_pipeline_runner', origin=origin, observed_at=job.finished_at)
        if job.status in ('FAILED', 'TIMED_OUT'):
            # unittest can write its entire traceback to stdout. Keep streams and exact
            # line bounds separate, with a bounded excerpt, without inferring a cause.
            observations = [{'id': 'job-' + str(job.pk), 'statement':
                'Job ' + job.job_key + ' : ' + job.status + '; exit_code=' + str(job.exit_code) + '.',
                'observed_at': job.finished_at.isoformat(), 'available_at': job.finished_at.isoformat()}]
            for stream in ('stdout', 'stderr'):
                text = getattr(job, stream)
                if text:
                    excerpt = text[:3000]
                    observations.append({'id': 'job-' + str(job.pk) + '-' + stream,
                        'statement': excerpt, 'stream': stream, 'start_line': 1,
                        'end_line': len(excerpt.splitlines()), 'excerpt_truncated': len(text) > len(excerpt),
                        'observed_at': job.finished_at.isoformat(), 'available_at': job.finished_at.isoformat()})
            put(run, 'OBSERVATIONS', {'observations': observations,
                'decision_at': job.finished_at.isoformat()}, job=job, producer='bounded_pipeline_runner_v2',
                origin=origin, observed_at=job.finished_at)
            emit(run, 'job_failed', 'job_failed:' + str(job.pk), job)
        if job.stage == 'TESTS' and job.finished_at:
            emit(run, 'tests_completed', 'tests_completed:' + str(job.pk), job)
    # Job-level unittest status is not a fabricated per-test rerun/coverage report.
    if latest and all(j.duration_ms is not None for j in latest.values()):
        stats = {key: {'duration_s': j.duration_ms / 1000, 'min_s': j.duration_ms / 1000,
            'max_s': j.duration_ms / 1000, 'stddev_s': 0, 'samples': 1} for key, j in latest.items()}
        put(run, 'JOB_TIMINGS', {'duration_statistics': stats, 'metadata': {'source': 'single_measured_run',
            'commit_sha': run.commit.sha, 'excludes_runner_queue': True, 'low_confidence': True}},
            producer='bounded_pipeline_runner', origin=origin, observed_at=run.finished_at)
    history = list(PipelineRun.objects.filter(repository=run.repository, mode=run.mode,
        manifest_sha256=run.manifest_sha256, finished_at__lte=run.finished_at,
        started_at__isnull=False, status__in=PIPELINE_TERMINAL).prefetch_related('jobs').order_by('-finished_at')[:100])
    rows = [{'id': str(r.pk), 'pipeline_type': run.manifest_sha256, 'status':
             {'SUCCEEDED': 'success', 'CANCELLED': 'cancelled'}.get(r.status, 'failed'),
             'duration_min': (r.finished_at-r.started_at).total_seconds()/60,
             'finished_at': r.finished_at.isoformat(), 'available_at': r.finished_at.isoformat()} for r in history]
    if rows:
        previous_report = run.evidence.filter(kind='PIPELINE_HISTORY', producer='same_repo_mode_manifest_history_v2').first()
        reported_at = previous_report.observed_at if previous_report else timezone.now()
        if reported_at <= run.finished_at:
            raise ValidationError('report_collection_must_follow_pipeline_completion')
        put(run, 'PIPELINE_HISTORY', {'runs': rows, 'period_start': min(r.started_at for r in history).isoformat(),
            # Backend period is [start, end). This is an interval boundary, NOT
            # an invented completion time. Decision uses the real collection time.
            'period_end': (run.finished_at + timedelta(microseconds=1)).isoformat(), 'decision_at': reported_at.isoformat()},
            producer='same_repo_mode_manifest_history_v2', origin=origin, observed_at=reported_at)
    def execution_shape(item):
        return sorted((j.job_key, j.command_id, j.attempt, j.status) for j in item.jobs.all())

    shape = execution_shape(run)
    prior = [r for r in history if r.pk != run.pk and r.finished_at < run.started_at
             and r.status == run.status and execution_shape(r) == shape]
    if run.started_at and len(prior) >= 3:
        cohort = hashlib.sha256(encoded([str(run.repository_id), run.mode, run.manifest_sha256, run.status, shape])).hexdigest()
        put(run, 'METRIC_SERIES', {'context': cohort, 'history': [
            {'value': (r.finished_at-r.started_at).total_seconds(), 'context': cohort,
             'available_at': r.finished_at.isoformat()} for r in prior],
            'observed_value': (run.finished_at-run.started_at).total_seconds(),
            'decision_at': run.finished_at.isoformat(), 'metadata': {'unit': 'seconds', 'cohort_size': len(prior),
                'matching': 'repository, mode, manifest, terminal status, commands, attempts and job statuses',
                'limitations': 'Machine load and unrecorded environment changes are not controlled.'}},
            producer='same_execution_shape_history_v2', origin=origin, observed_at=run.finished_at)
    emit(run, 'pipeline_completed', 'pipeline_completed')
    emit(run, 'release_requested', 'release_review')  # Advisory safety review, no deployment.


def import_evidence(user, run_id, *, kind, payload, observed_at, synthetic=False, sensitive_values=()):
    run = owned_pipeline(user, run_id)
    if run.repository.project.archived:
        raise ValidationError('project_archived')
    if timezone.is_naive(observed_at) or observed_at > timezone.now():
        raise ValidationError('future_observation_refused')
    require_public_content(payload, sensitive_values=sensitive_values)
    # Context in an import is an assertion to check, never ownership authority.
    # The URL and request.user already selected the only admissible pipeline.
    job = None
    meta = payload.get('_evidence') if isinstance(payload, dict) else None
    if isinstance(meta, dict) and isinstance(meta.get('context'), dict) and meta['context'].get('job_id'):
        job = run.jobs.filter(pk=meta['context']['job_id']).first()
        if job is None:
            raise ValidationError('WRONG_JOB')
    item = put(run, kind, payload, job=job, producer='django_user:' + str(user.pk),
        origin='SYNTHETIC_TEST' if synthetic else 'USER_IMPORT', observed_at=observed_at)
    emit(run, 'evidence_added', 'evidence:' + str(item.pk))
    return item
