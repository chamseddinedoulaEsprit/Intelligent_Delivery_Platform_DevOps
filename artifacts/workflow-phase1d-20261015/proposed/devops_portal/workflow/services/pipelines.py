"""Local demo orchestration, isolated from 8005 and every business analyzer."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction, IntegrityError
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone

from console.identity import require_user
from workflow.models import Repository, Commit, PipelineRun, JobRun, JobDependency
from .portal import owned_repository
from .git_reader import GitReader
from .pipeline_manifest import validate_manifest, digest
from .pipeline_commands import SOURCE_PATHS, verify_sources
from .pipeline_process import run_trusted

PIPELINE_TERMINAL = {'SUCCEEDED', 'FAILED', 'COMPLETED_WITH_ERRORS', 'CANCELLED'}
JOB_TERMINAL = {'SUCCEEDED', 'FAILED', 'TIMED_OUT', 'SKIPPED', 'CANCELLED'}
WORKER = Path(__file__).with_name('pipeline_worker.py').resolve()


def owned_pipeline(user, run_id):
    require_user(user)
    return get_object_or_404(PipelineRun.objects.filter(repository__project__owner_user=user,
        repository__project__owner_key__isnull=True), pk=run_id)


def _write(row, status, **fields):
    """Internal validated compare-and-swap. Public queryset.update is forbidden."""
    old_status, old_updated = row.status, row.updated_at
    if isinstance(row, PipelineRun):
        transitions = {'WAITING_ARTIFACT': {'QUEUED', 'CANCELLED'}, 'QUEUED': {'RUNNING', 'CANCELLED'},
                       'RUNNING': PIPELINE_TERMINAL | {'RUNNING'}}
        allowed = {'started_at', 'finished_at', 'failure_summary', 'cancel_requested'}
        if old_status == 'WAITING_ARTIFACT' and status == 'QUEUED':
            allowed |= {'manifest_snapshot', 'manifest_sha256'}
    else:
        transitions = {'QUEUED': {'RUNNING', 'SKIPPED', 'CANCELLED'}, 'RUNNING': {'SUCCEEDED', 'FAILED', 'TIMED_OUT', 'CANCELLED'}}
        allowed = {'started_at', 'finished_at', 'duration_ms', 'exit_code', 'skip_reason',
                   'error_summary', 'stdout', 'stderr', 'output_truncated', 'execution_context'}
    if status not in transitions.get(old_status, set()) or set(fields) - allowed:
        raise ValidationError('invalid_run_transition')
    for key, value in fields.items():
        setattr(row, key, value)
    row.status, row.updated_at = status, timezone.now()
    row.full_clean()
    values = {key: getattr(row, key) for key in fields}
    values.update(status=status, updated_at=row.updated_at)
    count = models.QuerySet(model=type(row), using=row._state.db).filter(
        pk=row.pk, status=old_status, updated_at=old_updated).update(**values)
    if count != 1:
        raise ValidationError('run_concurrent_transition')


def _finish_time(started=None):
    now = timezone.now()
    return max(now, started) if started else now


def _jobs(run, manifest):
    rows = {}
    for spec in manifest['jobs']:
        rows[spec['job_key']] = JobRun.objects.create(pipeline_run=run,
            **{k: spec[k] for k in ('job_key', 'stage', 'command_id', 'timeout_s', 'max_attempts')})
    for spec in manifest['jobs']:
        for parent in spec['needs']:
            JobDependency.objects.create(job=rows[spec['job_key']], prerequisite=rows[parent])


def create_pipeline(user, project_id, repository_id, commit_id, *, request_key,
                    mode='LOCAL_DEMO', trigger='MANUAL', manifest=None, rerun_of=None):
    repository = owned_repository(user, project_id, repository_id)
    commit = get_object_or_404(Commit.objects.filter(repository=repository), pk=commit_id)
    try:
        key = uuid.UUID(str(request_key))
    except (ValueError, TypeError, AttributeError):
        raise ValidationError('invalid_request_key') from None
    parent = owned_pipeline(user, rerun_of) if rerun_of else None
    validated = validate_manifest(manifest) if manifest is not None else None
    fingerprint = digest({'repository': str(repository.pk), 'commit': str(commit.pk), 'mode': mode,
        'trigger': trigger, 'manifest': validated, 'rerun_of': str(parent.pk) if parent else None})

    def replay(existing):
        if existing.repository.project.owner_user_id != user.pk:
            raise Http404()
        if existing.request_fingerprint != fingerprint:
            raise ValidationError('request_key_payload_conflict')
        return existing

    existing = PipelineRun.objects.filter(request_key=key).first()
    if existing:
        return replay(existing)
    if repository.registration_status != 'VALID' or repository.project.archived:
        raise ValidationError('pipeline_repository_unavailable')
    try:
        with transaction.atomic():
            run = PipelineRun.objects.create(repository=repository, commit=commit, request_key=key,
                request_fingerprint=fingerprint, mode=mode, trigger=trigger, rerun_of=parent,
                manifest_snapshot=validated or {}, manifest_sha256=digest(validated) if validated else None,
                status='QUEUED' if validated else 'WAITING_ARTIFACT')
            if validated:
                _jobs(run, validated)
            return run
    except (IntegrityError, ValidationError):
        existing = PipelineRun.objects.filter(request_key=key).first()
        if existing:
            return replay(existing)
        raise


def attach_manifest(user, run_id, manifest=None):
    run = owned_pipeline(user, run_id)
    if run.status != 'WAITING_ARTIFACT':
        raise ValidationError('manifest_attachment_state')
    if manifest is None:
        repository = run.repository
        if not repository.manifest_path or not repository.manifest_sha256:
            raise ValidationError('manifest_not_available')
        reader = GitReader(repository.pk, project_id=repository.project_id)
        raw = reader.read_file(run.commit.sha, repository.manifest_path, max_bytes=32768)
        if hashlib.sha256(raw).hexdigest() != repository.manifest_sha256:
            raise ValidationError('manifest_pinned_hash_mismatch')
        try:
            manifest = json.loads(raw.decode('utf-8'))
        except (ValueError, UnicodeError, RecursionError):
            raise ValidationError('manifest_json_invalid') from None
    validated = validate_manifest(manifest)
    with transaction.atomic():
        _write(run, 'QUEUED', manifest_snapshot=validated, manifest_sha256=digest(validated))
        _jobs(run, validated)
    return run


def cancel_pipeline(user, run_id):
    run = owned_pipeline(user, run_id)
    if run.status in PIPELINE_TERMINAL:
        return run
    with transaction.atomic():
        if run.status == 'RUNNING':
            _write(run, 'RUNNING', cancel_requested=True)
        else:
            _write(run, 'CANCELLED', cancel_requested=True, finished_at=_finish_time())
            _cancel_jobs(run)
    return run


@contextmanager
def _local_lock():
    path = settings.RUNTIME / 'pipeline-worker.lock'
    with path.open('a+b') as handle:
        handle.write(b'0')
        handle.flush()
        handle.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == 'nt':
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _eligible(run):
    repository = Repository.objects.get(pk=run.repository_id)
    if run.mode != 'LOCAL_DEMO' or repository.kind != 'SIMULATION' or repository.registration_status != 'VALID' or repository.project.archived:
        raise ValidationError('local_runner_simulation_only')
    return repository


def _snapshot(run):
    repository = _eligible(run)
    reader = GitReader(repository.pk, project_id=repository.project_id)
    sources = {name: reader.read_file(run.commit.sha, name, max_bytes=1024) for name in SOURCE_PATHS}
    hashes = verify_sources(sources)
    return sources, hashes


def _cancel_jobs(run):
    for job in run.jobs.filter(status='QUEUED'):
        _write(job, 'CANCELLED', finished_at=_finish_time(), error_summary='pipeline_cancelled')


def _latest(run):
    result = {}
    for job in run.jobs.order_by('job_key', 'attempt'):
        result[job.job_key] = job
    return result


def _retry(job):
    with transaction.atomic():
        next_job = JobRun.objects.create(pipeline_run=job.pipeline_run, job_key=job.job_key,
            stage=job.stage, command_id=job.command_id, timeout_s=job.timeout_s,
            max_attempts=job.max_attempts, attempt=job.attempt + 1)
        for parent in job.needs.all():
            JobDependency.objects.create(job=next_job, prerequisite=parent)
        # Only queued dependents change. Past attempts and their edges remain intact.
        edges = list(job.dependent_edges.select_related('job').filter(job__status='QUEUED'))
        for edge in edges:
            models.QuerySet(model=JobDependency).filter(pk=edge.pk).delete()
            JobDependency.objects.create(job=edge.job, prerequisite=next_job)
    return next_job


def _execute(run, job, sources, hashes, deadline):
    started_ns = time.monotonic_ns()
    _eligible(run)
    context = {'version': 1, 'commit_sha': run.commit.sha, 'manifest_sha256': run.manifest_sha256,
               'command_id': job.command_id, 'source_hashes': hashes,
               'worker_sha256': hashlib.sha256(WORKER.read_bytes()).hexdigest()}
    _write(job, 'RUNNING', started_at=_finish_time(run.started_at), execution_context=context)
    remaining = (deadline - time.monotonic_ns()) / 1e9
    if remaining <= 0:
        outcome = {'status': 'TIMED_OUT', 'exit_code': None,
                   'duration_ms': max(0, (time.monotonic_ns() - started_ns) // 1000000),
                   'error_summary': 'pipeline_execution_budget'}
    else:
        with TemporaryDirectory(prefix='idp-approved-fixture-') as folder:
            for name, raw in sources.items():
                (Path(folder) / name).write_bytes(raw)
            outcome = run_trusted([str(Path(sys.executable).resolve()), '-I', '-S', '-B', str(WORKER), job.command_id],
                folder, timeout_s=min(job.timeout_s, remaining),
                cancelled=lambda: PipelineRun.objects.get(pk=run.pk).cancel_requested)
    status = outcome.pop('status')
    _write(job, status, finished_at=_finish_time(job.started_at), **outcome)


def orchestrate(user, run_id):
    run = owned_pipeline(user, run_id)
    if run.status in PIPELINE_TERMINAL:
        return run  # Replays never repeat an execution.
    if run.status != 'QUEUED':
        raise ValidationError('pipeline_not_queued')
    _eligible(run)  # REAL is refused before claiming or spawning anything.
    with _local_lock():
        _write(run, 'RUNNING', started_at=timezone.now())
        active_started_ns = time.monotonic_ns()
        try:
            if validate_manifest(run.manifest_snapshot) != run.manifest_snapshot:
                raise ValidationError('pipeline_manifest_changed')
            sources, hashes = _snapshot(run)
            deadline = time.monotonic_ns() + 60 * 1000000000
            while True:
                run.refresh_from_db()
                if run.cancel_requested:
                    _cancel_jobs(run)
                    _write(run, 'CANCELLED', finished_at=_finish_time(run.started_at))
                    return run
                latest = _latest(run)
                queued = [row for row in latest.values() if row.status == 'QUEUED']
                if not queued:
                    break
                progressed = False
                for job in queued:
                    parents = list(job.needs.all())
                    if any(p.status not in JOB_TERMINAL for p in parents):
                        continue
                    progressed = True
                    if any(p.status != 'SUCCEEDED' for p in parents):
                        _write(job, 'SKIPPED', finished_at=_finish_time(), skip_reason='prerequisite_not_succeeded')
                    elif time.monotonic_ns() >= deadline:
                        _write(job, 'SKIPPED', finished_at=_finish_time(), skip_reason='pipeline_execution_budget')
                    else:
                        active_started_ns = time.monotonic_ns()
                        _execute(run, job, sources, hashes, deadline)
                        if job.status in ('FAILED', 'TIMED_OUT') and job.attempt < job.max_attempts:
                            _retry(job)
                    # Refresh dependency rows after each attempt/retry before selecting another job.
                    break
                if not progressed:
                    raise ValidationError('pipeline_dependencies_not_ready')
            states = [row.status for row in _latest(run).values()]
            infrastructure = any(row.status == 'TIMED_OUT' or row.error_summary or
                row.skip_reason == 'pipeline_execution_budget' for row in _latest(run).values())
            status = 'COMPLETED_WITH_ERRORS' if infrastructure else ('FAILED' if any(s != 'SUCCEEDED' for s in states) else 'SUCCEEDED')
            last = max([run.started_at, *[j.finished_at for j in run.jobs.all() if j.finished_at]])
            _write(run, status, finished_at=_finish_time(last), failure_summary='' if status == 'SUCCEEDED' else 'pipeline_jobs_not_all_succeeded')
        except Exception:
            # No raw exception, source text, path, token or provider output in stored summaries.
            for job in run.jobs.filter(status='RUNNING'):
                _write(job, 'FAILED', finished_at=_finish_time(job.started_at),
                       duration_ms=max(0, (time.monotonic_ns() - active_started_ns) // 1000000),
                       exit_code=None, error_summary='runner_internal_error')
            for job in run.jobs.filter(status='QUEUED'):
                _write(job, 'SKIPPED', finished_at=_finish_time(), skip_reason='runner_or_source_refused')
            run.refresh_from_db()
            if run.status == 'RUNNING':
                _write(run, 'COMPLETED_WITH_ERRORS', finished_at=_finish_time(run.started_at),
                       failure_summary='runner_or_source_refused')
        return run
