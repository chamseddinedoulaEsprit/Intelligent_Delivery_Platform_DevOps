import uuid
from statistics import median
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from console.identity import require_user
from workflow.models import Repository, PipelineRun
from workflow.services.pipelines import owned_pipeline, create_pipeline, orchestrate
from delivery.models import ExecutionTicket, InterventionProposal, Artifact
from .evidence import collect_commit, collect_finished, emit
from .dispatch import refresh_plan


def demo_manifest():
    keys = ('checks', 'build', 'tests', 'prepare', 'delivery', 'observe')
    stages = ('CHECKS', 'BUILD', 'TESTS', 'PREPARE', 'DEMO_DELIVERY', 'OBSERVE')
    return {'version': 1, 'jobs': [{'job_key': k, 'stage': stages[n], 'command_id': 'demo.' + k + '.v1',
        'needs': [keys[n-1]] if n else [], 'timeout_s': 5, 'max_attempts': 1} for n, k in enumerate(keys)]}


def new_pipeline(user, repository_id, commit_id, request_key):
    require_user(user)
    from django.shortcuts import get_object_or_404
    repo = get_object_or_404(Repository, pk=repository_id, project__owner_user=user, project__owner_key__isnull=True)
    run = create_pipeline(user, repo.project_id, repo.pk, commit_id, request_key=request_key, manifest=demo_manifest())
    collect_commit(user, run.pk)
    refresh_plan(user, run.pk)
    return run


def queue_pipeline(user, run_id):
    run = owned_pipeline(user, run_id)
    if run.status != 'QUEUED' or run.repository.kind != 'SIMULATION' or run.mode != 'LOCAL_DEMO':
        raise ValidationError('only_queued_simulation_can_start')
    if run.repository.project.archived:
        raise ValidationError('project_archived')
    ticket, _ = ExecutionTicket.objects.get_or_create(pipeline=run)
    return ticket


def work_once():
    ticket = ExecutionTicket.objects.filter(status='QUEUED').select_related('pipeline__repository__project__owner_user').order_by('created_at').first()
    if not ticket or not ExecutionTicket.objects.filter(pk=ticket.pk, status='QUEUED').update(status='RUNNING'):
        return False
    try:
        user = ticket.pipeline.repository.project.owner_user
        require_user(user)
        orchestrate(user, ticket.pipeline_id)
        collect_finished(user, ticket.pipeline_id)
        refresh_plan(user, ticket.pipeline_id)
        ticket.status = 'DONE'
    except Exception:
        ticket.status, ticket.error_code = 'FAILED', 'pipeline_worker_failed_no_automatic_retry'
    ticket.save()
    return True


def propose(user, run_id, *, title, artifact_id):
    run = owned_pipeline(user, run_id)
    from django.shortcuts import get_object_or_404
    artifact = get_object_or_404(Artifact, pk=artifact_id, pipeline=run, kind='ACTION_PROPOSAL')
    with transaction.atomic():
        proposal = InterventionProposal.objects.create(pipeline=run, title=title, action_artifact=artifact)
        emit(run, 'intervention_proposed', 'proposal:' + str(proposal.pk))
        refresh_plan(user, run.pk)
    return proposal


def analytics(user):
    require_user(user)
    # Display sample bounds; never conflate the last 100 demo runs with production KPIs.
    query = PipelineRun.objects.filter(repository__project__owner_user=user,
        repository__project__owner_key__isnull=True).select_related('repository').order_by('-created_at')
    rows = list(query[:100])
    cohorts = {}
    for run in rows:
        key = (str(run.repository_id), run.mode, run.manifest_sha256)
        c = cohorts.setdefault(key, {'repository': run.repository.name, 'mode': run.mode,
            'manifest': run.manifest_sha256, 'total': 0, 'succeeded': 0, 'failed': 0, 'cancelled': 0, 'active': 0, 'durations': []})
        c['total'] += 1
        if run.status == 'SUCCEEDED': c['succeeded'] += 1
        elif run.status in ('FAILED', 'COMPLETED_WITH_ERRORS'): c['failed'] += 1
        elif run.status == 'CANCELLED': c['cancelled'] += 1
        else: c['active'] += 1
        if run.started_at and run.finished_at:
            c['durations'].append((run.finished_at-run.started_at).total_seconds())
    for c in cohorts.values():
        denominator = c['succeeded'] + c['failed']
        c['success_pct'] = round(100*c['succeeded']/denominator, 1) if denominator else None
        c['median_s'] = round(median(c['durations']), 3) if c['durations'] else None
    return rows, list(cohorts.values())
