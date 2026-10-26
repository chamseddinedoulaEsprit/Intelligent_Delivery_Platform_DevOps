"""Only the existing authenticated backend worker invokes analyzers."""
import hashlib
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from console.authorization import bind_run, session_token, check_business_input, safe_payload
from console.identity import owner_for_user
from console.models import WorkflowRun as BackendRun
from console.services import Backend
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


def prepare(event, spec):
    evidence, inputs, missing = [], {}, []
    for kind in spec.artifacts:
        candidates = Artifact.objects.filter(pipeline=event.pipeline, kind=kind).order_by('-created_at', '-pk')
        if kind == 'ACTION_PROPOSAL' and event.kind == 'intervention_proposed':
            proposal = InterventionProposal.objects.filter(pipeline=event.pipeline,
                pk=event.event_key.removeprefix('proposal:')).first()
            candidates = candidates.filter(pk=proposal.action_artifact_id) if proposal else candidates.none()
        if kind in ('JOB_LOG', 'OBSERVATIONS') and event.job_id:
            # Prefer the matching job; explicit unscoped reports remain user imports, not measurements.
            if candidates.filter(job=event.job).exists():
                candidates = candidates.filter(job=event.job)
            else:
                candidates = candidates.filter(job__isnull=True)
        elif kind == 'JOB_LOG':
            candidates = candidates.filter(job=event.job) if event.job_id else candidates.filter(job__isnull=True)
        item = candidates.first()
        if item is None:
            missing.append('Fournir ' + kind + ' pour ce commit et cette exécution.')
            continue
        if hashlib.sha256(encoded(item.payload)).hexdigest() != item.sha256:
            missing.append('Intégrité de la preuve refusée : ' + kind)
            continue
        evidence.append(str(item.pk))
        inputs.update({k: v for k, v in item.payload.items() if k in spec.fields})
        if kind == 'JOB_LOG' and spec.identifier == '1.07':
            inputs['query_text'] = item.payload.get('log', '')[:8000]
            inputs['decision_at'] = event.created_at.isoformat()
        if kind == 'JOB_LOG' and spec.identifier == '2.03':
            inputs['logs'] = [{'id': str(item.pk), 'text': item.payload.get('log', ''),
                              'available_at': item.observed_at.isoformat()}]
            inputs['decision_at'] = event.created_at.isoformat()
    if spec.identifier == '3.06':
        missing.append('Connecteur sécurisé de couverture vers 8005 non activé ; aucun chemin local transmis.')
    else:
        for field in REQUIRED[spec.identifier]:
            if field not in inputs or inputs[field] is None:
                missing.append('Champ requis absent : ' + field)
        # A field name alone is not evidence. Validate its basic shape before backend submission.
        list_fields = {'test_attempts', 'documents', 'observations', 'logs', 'components', 'candidates', 'iac_resources', 'history', 'runs'}
        object_fields = {'action', 'checks', 'policy', 'expected_config', 'current_config', 'pipeline_graph', 'duration_statistics'}
        text_fields = {'log', 'query_text', 'manifest_type', 'manifest_text', 'reference_version', 'workflow_yaml', 'context'}
        for name in REQUIRED[spec.identifier]:
            if name not in inputs:
                continue
            value = inputs[name]
            if ((name in list_fields and (not isinstance(value, list) or not value)) or
                (name in object_fields and not isinstance(value, dict)) or
                (name in text_fields and (not isinstance(value, str) or not value.strip()))):
                missing.append('Champ vide ou format invalide : ' + name)
        if spec.identifier == '1.04' and isinstance(inputs.get('test_attempts'), list) and len(inputs['test_attempts']) < 3:
            missing.append('Fournir au moins trois reruns ; leur comparabilité sera vérifiée par l’analyseur.')
    if spec.identifier == '1.02' and event.pipeline.started_at:
        missing.append('Prédiction pré-exécution fermée : le pipeline a déjà démarré.')
    return inputs, evidence, missing


def refresh_plan(user, run_id):
    run = owned_pipeline(user, run_id)
    for event in run.events.exclude(kind='evidence_added').order_by('created_at'):
        for spec in SPECS.values():
            if spec.event != event.kind:
                continue
            row, _ = AnalysisRun.objects.get_or_create(event=event, analyzer=spec.identifier)
            if row.backend_run_id or row.status not in ('WAITING_DATA', 'READY'):
                continue  # Frozen inputs for submitted analyses, never silently recomputed.
            inputs, evidence, missing = prepare(event, spec)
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
            inputs={row.analyzer: row.input_snapshot}, state='authorization_pending')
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
                legacy = payload.get('results', [])
                failed = entry.get('state') != 'completed' or payload.get('status') == 'error' or any(
                    r.get('status') in ('blocked', 'error', 'failed') for r in legacy if isinstance(r, dict))
                row.status = 'FAILED' if failed else 'NEEDS_DATA' if payload.get('status') == 'needs_data' else 'SUCCEEDED'
                validation = payload.get('validation') or {}
                if row.status == 'SUCCEEDED' and (not isinstance(validation, dict) or
                    any(validation.get(k) is False for k in ('schema_ok', 'references_ok', 'numbers_ok'))):
                    row.status, row.error_code = 'FAILED', 'backend_validation_failed'
                if not isinstance(validation, dict):
                    validation = {}
                if not payload.get('status') and not legacy:
                    row.status, row.error_code = 'FAILED', 'backend_contract_missing'
                source = validation.get('source', 'non renseigné')
                model = payload.get('model') or validation.get('model')
                row.engine_observed = (str(source) + ' · ' + (str(model) if model else 'modèle non communiqué par le backend'))[:160]
    row.save()
    return row
