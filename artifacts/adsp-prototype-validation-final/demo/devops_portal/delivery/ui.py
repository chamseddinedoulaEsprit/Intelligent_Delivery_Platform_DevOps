"""Read-only presentation projections. Never refresh, dispatch or execute work."""
import hashlib
import json
from django.http import JsonResponse
from django.utils import timezone

LABELS = {
    'QUEUED': 'En attente', 'PENDING': 'En attente', 'RUNNING': 'En cours',
    'SUCCEEDED': 'Réussi', 'COMPLETED': 'Terminé', 'FAILED': 'Échec',
    'COMPLETED_WITH_ERRORS': 'Terminé avec erreurs', 'TIMED_OUT': 'Délai dépassé',
    'CANCELLED': 'Annulé', 'SKIPPED': 'Non exécuté', 'WAITING_DATA': 'Preuves à compléter',
    'NEEDS_DATA': 'Preuves à compléter', 'WAITING_ARTIFACT': 'Rapport requis',
    'READY': 'Prêt à analyser', 'WAITING_RESULTS': 'En attente du backend',
    'WAITING_APPROVAL': 'Autorisation requise', 'REQUESTING': 'Demande en cours',
    'BLOCKED': 'Bloqué', 'PARTIAL': 'Résultat partiel',
}
TRACE_LABELS = {'plan': 'Plan', 'delegate': 'Délégation', 'observe': 'Observation',
    'explain': 'Explication', 'explanation': 'Explication', 'evaluate': 'Évaluation',
    'judge': 'Juge', 'decide': 'Décision', 'final': 'Réponse', 'fallback': 'Repli',
    'retry': 'Nouvelle tentative', 'correct': 'Correction', 'external_review': 'Audit IA externe',
    'authorize': 'Autorisation humaine'}
ROLE_LABELS = {'developer': 'Développeur', 'investigation': 'Investigation',
    'security': 'Sécurité', 'delivery': 'Livraison'}
ACTIVE = {'QUEUED', 'RUNNING', 'REQUESTING', 'WAITING_RESULTS'}


def label(state):
    return LABELS.get(state, 'État enregistré')


def version(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def response(data):
    result = JsonResponse(data)
    result['Cache-Control'] = 'private, no-store'
    result['X-Content-Type-Options'] = 'nosniff'
    return result


def pipeline_snapshot(run, user):
    from delivery.models import AnalysisRun
    jobs = [{'id': str(j.pk), 'status': j.status, 'label': label(j.status)} for j in run.jobs.all()]
    from delivery.registry import SPECS, title
    analyses = [{'id': str(a.pk), 'idea': a.analyzer, 'name': title(a.analyzer) if a.analyzer in SPECS else a.analyzer, 'status': a.status,
        'label': label(a.status), 'version': version([a.status, a.result, a.missing, a.error_code])}
        for a in AnalysisRun.objects.filter(event__pipeline=run).order_by('analyzer','created_at')]
    latest = run.investigations.filter(requested_by=user,
        summary__has_key='agentic_orchestrator').order_by('-created_at').first()
    answer = (latest.summary.get('agentic_orchestrator', {}).get('final') if latest else None)
    data = {'status': run.status, 'label': label(run.status), 'jobs': jobs,
        'analyses': analyses, 'has_agent_answer': bool(answer),
        'active': run.status in ACTIVE or any(a['status'] in ACTIVE for a in analyses)}
    data['version'] = version([data, answer])
    return data


def user_snapshot(user):
    """Fingerprint of everything this user's pages can show. Only a hash leaves the server.

    Count + last update per table catches saves; (id, status) lists also catch bulk .update()
    calls, which do not touch updated_at.
    """
    from django.db.models import Count, Max
    from ci_integration.models import CIConnection, CIImport
    from delivery.models import AnalysisRun, Artifact, InterventionProposal
    from prototype_lab.models import PrototypeRun
    from supervisor.models import Investigation, InvestigationStep
    from workflow.models import Commit, Project, Repository
    from workflow.pipeline_models import JobRun, PipelineRun
    own = {'owner_user': user, 'owner_key__isnull': True}
    def scoped(prefix):
        return {prefix + key: value for key, value in own.items()}
    tables = [
        (Project.objects.filter(**own), 'updated_at', None),
        (Repository.objects.filter(**scoped('project__')), 'updated_at', None),
        (Commit.objects.filter(**scoped('repository__project__')), 'updated_at', None),
        (PipelineRun.objects.filter(**scoped('repository__project__')), 'updated_at', 'status'),
        (JobRun.objects.filter(**scoped('pipeline_run__repository__project__')), 'updated_at', 'status'),
        (Artifact.objects.filter(**scoped('pipeline__repository__project__')), 'updated_at', None),
        (AnalysisRun.objects.filter(**scoped('event__pipeline__repository__project__')), 'updated_at', 'status'),
        (InterventionProposal.objects.filter(**scoped('pipeline__repository__project__')), 'updated_at', None),
        (CIConnection.objects.filter(**scoped('repository__project__')), 'updated_at', None),
        (CIImport.objects.filter(**scoped('pipeline__repository__project__')), 'updated_at', None),
        (Investigation.objects.filter(requested_by=user), 'updated_at', 'status'),
        (InvestigationStep.objects.filter(investigation__requested_by=user), 'updated_at', 'status'),
        (PrototypeRun.objects.filter(owner=user), 'created_at', 'state'),
    ]
    rows = []
    for queryset, stamp, status in tables:
        rows.append(queryset.aggregate(n=Count('pk'), last=Max(stamp)))
        if status:
            rows.append(sorted(map(list, queryset.values_list('pk', status))))
    return {'version': version(rows)}


def investigation_snapshot(inv, arrived=False, work=False):
    agentic = inv.summary.get('agentic_orchestrator', {})
    closed = bool(agentic.get('finished')) or inv.status in ('TIMED_OUT', 'CANCELLED')
    trace = [{'type': TRACE_LABELS.get(item.get('type'), 'Décision'),
        'llm_called': item.get('llm_called') is True} for item in agentic.get('trace', [])]
    steps = list(inv.steps.values_list('pk', 'status', 'analyzer'))
    # WAITING_APPROVAL is also the state of a reopened loop that is running: the run is idle only while
    # a specialist step really waits for the human authorization.
    awaiting = any(status == 'WAITING_APPROVAL' and analyzer for _, status, analyzer in steps)
    data = {'status': inv.status, 'label': label(inv.status), 'trace': trace,
        'active': not closed and not awaiting,
        'results_arrived': bool(arrived), 'work_available': bool(work),
        'has_agent_answer': bool(agentic.get('final')),
        'remaining_seconds': max(0, min(180, int((inv.deadline_at-timezone.now()).total_seconds())))}
    # Hashes signal changes without disclosing prompts, results, sessions or error strings.
    # A result arriving changes nothing in the investigation rows until the next turn reads it, so the
    # signals are part of the fingerprint: otherwise the page is never told to continue.
    data['version'] = version([inv.status, agentic, [s[:2] for s in steps], bool(arrived), bool(work)])
    return data
