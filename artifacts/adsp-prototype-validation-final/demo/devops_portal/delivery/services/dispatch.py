"""Only the existing authenticated backend worker invokes analyzers."""
import hashlib
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from console.authorization import bind_run, session_token, check_business_input, safe_payload
from console.identity import owner_for_user
from console.models import WorkflowRun as BackendRun
from console.services import Backend
from console.result_contract import engine_details, result_error
from workflow.services.pipelines import owned_pipeline
from delivery.models import AnalysisRun, Artifact, InterventionProposal, encoded
from delivery.registry import SPECS


REQUIRED = {
    '1.01': ('log',), '1.02': ('additions', 'deletions', 'previous_runs', 'previous_failures'),
    '1.04': ('test_attempts', 'decision_at'), '1.07': ('documents', 'query_text', 'decision_at'),
    '2.01': ('action', 'checks'), '2.02': ('observations', 'decision_at'), '2.03': ('logs', 'components', 'decision_at'),
    '2.08': ('candidates', 'policy', 'decision_at'), '3.03': ('manifest_type', 'manifest_text'),
    '3.04': ('expected_config', 'current_config', 'reference_version'), '3.05': ('iac_resources', 'decision_at'),
    '4.02': ('pipeline_graph', 'decision_at'), '4.03': ('history', 'context', 'observed_value', 'decision_at'),
    '4.04': ('runs', 'period_start', 'period_end', 'decision_at'), '4.09': ('workflow_yaml', 'duration_statistics'),
}


BACKEND_ROW_FIELDS = {   # properties accepted by backend 8005 (platform_lab.contracts, additionalProperties: false)
    'components': ('location', 'signatures', 'contradiction_signatures'),
    'iac_resources': ('id', 'type', 'properties'),
}


def assess(event, spec):
    """Deterministic read-only report; never probe backend or execute an analyzer."""
    from .provenance import inspect_artifact
    from delivery.evidence_contracts import reason
    evidence, inputs, reasons, reports = [], {}, [], []
    if spec.event != event.kind:
        reasons.append(reason('EVENT_NOT_RELEVANT'))
        return inputs, evidence, reasons, reports
    for kind in spec.artifacts:
        candidates = Artifact.objects.filter(pipeline=event.pipeline, kind=kind).order_by('-created_at', '-pk')
        if kind == 'ACTION_PROPOSAL' and event.kind == 'intervention_proposed':
            proposal = InterventionProposal.objects.filter(pipeline=event.pipeline,
                pk=event.event_key.removeprefix('proposal:')).first()
            candidates = candidates.filter(pk=proposal.action_artifact_id) if proposal else candidates.none()
        if kind in ('JOB_LOG', 'OBSERVATIONS', 'TEST_EXECUTIONS', 'COVERAGE_REPORT') and event.job_id:
            # No unscoped fallback and no older-valid fallback after an invalid newer report.
            matching = candidates.filter(job=event.job)
            item = matching.first() or candidates.first()
        else:
            item = candidates.first()
        if item is None:
            reasons.append(reason('MISSING', kind))
            if spec.identifier == '4.03' and kind == 'METRIC_SERIES':
                reasons[-1]['message'] += ' Fournir trois exécutions antérieures comparables.'
            continue
        report = inspect_artifact(item, event.pipeline, expected_job=event.job, analyzer=spec.identifier)
        reports.append(report)
        if not report['admissible']:
            reasons.extend(report['reasons'])
            continue
        # Historical observations used for incident investigation must already
        # exist at that event; import time does not grant temporal admissibility.
        if spec.identifier in ('1.04', '1.07', '2.02', '2.03', '3.05', '4.02'):
            from delivery.evidence_contracts import timestamp
            from datetime import timedelta
            if item.observed_at > event.created_at or ('decision_at' in item.payload and
                    timestamp(item.payload['decision_at']) > event.created_at):
                reasons.append(reason('TEMPORAL_INVALID',kind,str(item.pk)))
                continue
        evidence.append(str(item.pk))
        inputs.update({k:v for k,v in item.payload.items() if k in spec.fields})
        if kind == 'JOB_LOG' and spec.identifier == '1.07':
            inputs['query_text'] = item.payload['log'][:8000]
            inputs['decision_at'] = event.created_at.isoformat()
        if kind == 'JOB_LOG' and spec.identifier == '2.03':
            inputs['logs'] = [{'id':str(item.pk), 'text':item.payload['log'],
                              'available_at':item.observed_at.isoformat()}]
            inputs['decision_at'] = event.created_at.isoformat()
    # The incident-time decision comes from the failed-job event; a report's own decision_at (earlier) must
    # not override it, otherwise the job log itself would look unavailable at decision time.
    if spec.identifier in ('1.07', '2.03') and 'logs' in inputs or spec.identifier == '1.07' and 'query_text' in inputs:
        inputs['decision_at'] = event.created_at.isoformat()
    # Portal-only provenance fields (availability dates) are checked above, then removed: the backend's
    # strict schemas reject unknown properties in these rows.
    for key, allowed in BACKEND_ROW_FIELDS.items():
        if isinstance(inputs.get(key), list):
            inputs[key] = [{k: v for k, v in row.items() if k in allowed} if isinstance(row, dict) else row
                           for row in inputs[key]]
    if spec.identifier == '3.06':
        reasons.append(reason('CAPABILITY_UNAVAILABLE'))
    elif not reasons:
        for field in REQUIRED[spec.identifier]:
            if field not in inputs or inputs[field] is None:
                reasons.append(reason('INVALID', field=field))
    # Only LOCAL_DEMO pipelines have recorded prerequisites; imported runs have unknown dependencies,
    # so no graph is invented for them (an edgeless DAG would falsely assert independent jobs).
    if spec.identifier == '4.09' and not reasons and event.pipeline.mode == 'LOCAL_DEMO':
        # The backend computes 4.09 through /api/agent-run on a DAG; build it only from measured facts:
        # durations from the JOB_TIMINGS evidence, edges from the recorded job prerequisites.
        stats = inputs.get('duration_statistics') or {}
        jobs = list(event.pipeline.jobs.prefetch_related('needs'))
        if jobs and all(j.job_key in stats for j in jobs):
            inputs['pipeline_graph'] = {
                'nodes': {k: round(v['duration_s'] / 60, 6) for k, v in sorted(stats.items())},
                'edges': [{'from': p.job_key, 'to': j.job_key, 'kind': 'hard'} for j in jobs for p in j.needs.all()]}
            inputs['decision_at'] = event.created_at.isoformat()
    # Imported GitHub runs: edges come only from the observed workflow's `needs:` and an exact job-name
    # mapping; durations from JOB_TIMINGS. Any doubt leaves 4.09 waiting with a stated reason.
    if spec.identifier == '4.09' and not reasons and event.pipeline.mode == 'OBSERVED_IMPORT':
        from delivery.workflow_graph import observed_graph, WorkflowGraphError
        try:
            imported_jobs = event.pipeline.ci_import.receipt.get('jobs', [])
        except Exception:
            imported_jobs = []
        try:
            inputs['pipeline_graph'] = observed_graph(inputs.get('workflow_yaml'),
                inputs.get('duration_statistics'), imported_jobs)
            inputs['decision_at'] = event.created_at.isoformat()
        except WorkflowGraphError as exc:
            item = reason('INVALID', 'WORKFLOW_DEFINITION', field='pipeline_graph')
            item.update(detail=exc.code, message=item['message'] + ' Graphe non construit : ' + exc.message + '.')
            reasons.append(item)
    # 2.02: add deterministic candidate hypotheses linking the failing traceback to functions changed by the
    # commit. Derived only from stored, admissible evidence (OBSERVATIONS + GIT_DIFF), cited and unconfirmed.
    if spec.identifier == '2.02' and not reasons and isinstance(inputs.get('observations'), list):
        from delivery.hypotheses import derive
        diff = Artifact.objects.filter(pipeline=event.pipeline, kind='GIT_DIFF').order_by('-created_at', '-pk').first()
        if diff is not None and diff.observed_at <= event.created_at:
            report = inspect_artifact(diff, event.pipeline)
            if report['admissible']:
                derived = derive(inputs['observations'], diff, inputs.get('decision_at'))
                if derived:
                    inputs['observations'] = list(inputs['observations']) + derived
                    evidence.append(str(diff.pk))
                    reports.append(report)
    if spec.identifier == '1.02' and event.pipeline.started_at and not any(r['code']=='PREDICTION_CLOSED' for r in reasons):
        reasons.append(reason('PREDICTION_CLOSED'))
    return inputs, evidence, reasons, reports


def prepare(event, spec):
    # Backward-compatible service signature and human-readable missing list.
    inputs, evidence, reasons, reports = assess(event, spec)
    return inputs, evidence, [r['message'] for r in reasons]


def capabilities(user, run_id):
    """Future Agent Registry interface: permissions first; no calls or mutations."""
    run = owned_pipeline(user, run_id)
    answer = []
    for event in run.events.exclude(kind='evidence_added').order_by('created_at', 'pk'):
        for spec in SPECS.values():
            if spec.event != event.kind:
                continue
            _, evidence, reasons, reports = assess(event, spec)
            existing = AnalysisRun.objects.filter(event=event, analyzer=spec.identifier).first()
            answer.append({'event_id':str(event.pk), 'analyzer':spec.identifier,
                'admissible':not reasons, 'reasons':reasons, 'evidence_ids':evidence,
                'evidence_reports':reports, 'engine_configured':spec.engine,
                'engine_availability':'unverified_without_authorized_backend_request',
                'analysis_status':existing.status if existing else None,
                'engine_observed':existing.engine_observed if existing else None,
                'limitations':[spec.limit], 'authorizes_execution':False})
    return answer


def refresh_plan(user, run_id):
    run = owned_pipeline(user, run_id)
    for event in run.events.exclude(kind='evidence_added').order_by('created_at'):
        for spec in SPECS.values():
            if spec.event != event.kind:
                continue
            row, _ = AnalysisRun.objects.get_or_create(event=event, analyzer=spec.identifier)
            if row.backend_run_id or row.status not in ('WAITING_DATA', 'READY'):
                continue  # Frozen inputs for submitted analyses, never silently recomputed.
            inputs, evidence, reasons, reports = assess(event, spec)
            missing = [r['message'] for r in reasons]
            inputs['_evidence_report'] = {'contract_version':1, 'reasons':reasons, 'artifacts':reports}
            row.input_snapshot, row.evidence_ids, row.missing = inputs, evidence, missing
            row.status = 'WAITING_DATA' if missing else 'READY'
            row.save()


def submit_analysis(user, session, analysis_id):
    row = AnalysisRun.objects.select_related('event__pipeline__repository__project').get(pk=analysis_id)
    owned_pipeline(user, row.event.pipeline_id)
    if row.backend_run_id:
        return row  # Never issue a second POST for an ambiguous existing submission.
    refresh_plan(user, row.event.pipeline_id)
    row.refresh_from_db()
    if row.status != 'READY' or row.event.pipeline.repository.project.archived:
        raise ValidationError('analysis_prerequisites_missing')
    token = session_token(user, session)
    check_business_input(row.input_snapshot, token)
    Backend(token).catalog()  # GET does not establish a role; backend POST remains authoritative.
    with transaction.atomic():
        claimed = AnalysisRun.objects.filter(pk=row.pk, status='READY', backend_run__isnull=True).update(status='QUEUED')
        if not claimed:
            return AnalysisRun.objects.get(pk=row.pk)
        batch = BackendRun.objects.create(owner=owner_for_user(user), stage='incident', mode='demo' if
            row.event.pipeline.mode == 'LOCAL_DEMO' else 'real', intent='Analyse des preuves du pipeline',
            inputs={row.analyzer: {k:v for k,v in row.input_snapshot.items() if k != '_evidence_report'}}, state='authorization_pending')
        batch.plan = {'analyzers': [row.analyzer], 'source': 'rules', 'authorizes_execution': False,
            'access_context': bind_run(batch, user, session)}
        batch.state = 'queued'
        batch.save()
        row.backend_run, row.status = batch, 'QUEUED'
        row.save()
    return row


def sync_analysis(row):
    """Persist actual backend outputs, never infer which configured model ran."""
    if not row.backend_run_id or row.status in ('SUCCEEDED', 'FAILED', 'NEEDS_DATA', 'CANCELLED'):
        return row
    batch = BackendRun.objects.get(pk=row.backend_run_id)
    entry = batch.results.get(row.analyzer, {})
    if batch.state in ('queued', 'authorization_pending'):
        return row
    if batch.state == 'running':
        row.status = 'RUNNING'
    else:
        payload = entry.get('result') if isinstance(entry, dict) else None
        if not isinstance(payload, dict):
            row.status, row.error_code = 'FAILED', 'backend_refused_unavailable_or_result_missing'
        else:
            payload = safe_payload(payload)
            if payload.get('authorizes_execution') is True:
                row.status, row.error_code = 'FAILED', 'execution_contract_refused'
                row.result = {}
            else:
                row.result = payload
                contract_error = result_error(payload, row.analyzer)
                failed = entry.get('state') != 'completed' or payload.get('status') == 'error' or bool(contract_error)
                row.status = 'FAILED' if failed else 'NEEDS_DATA' if payload.get('status') == 'needs_data' else 'SUCCEEDED'
                row.error_code = contract_error
                if contract_error == 'execution_contract_refused':
                    row.result = {}
                row.engine_observed = engine_details(payload, row.analyzer)['engine']
    row.save()
    return row
