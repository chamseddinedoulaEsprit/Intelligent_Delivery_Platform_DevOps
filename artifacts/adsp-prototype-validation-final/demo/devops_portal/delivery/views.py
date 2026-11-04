import json
import uuid
from django import forms
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from django.views.decorators.debug import sensitive_post_parameters
from django.utils import timezone
from console.authorization import AuthorizationUnavailable
from console.services import BackendError
from console.presentation import cards, critical_path
from workflow.models import Repository
from workflow.views import django_identity, _form, _sensitive_values
from workflow.services.portal import PortalInputError, display_text
from workflow.services.pipelines import owned_pipeline, cancel_pipeline
from delivery.models import Artifact, AnalysisRun, ExecutionTicket, encoded
from delivery.forms import NewPipelineForm, EvidenceForm, ProposalForm
from delivery.registry import SPECS, OBJECTIVES, title
from delivery.idea_explanations import idea_explanation
from delivery.experience import build_answer, error_text, tidy_card
from delivery.ui import pipeline_snapshot, response as ui_response
from delivery.services.workspace import analytics, new_pipeline, queue_pipeline, propose
from delivery.services.evidence import import_evidence
from delivery.services.dispatch import refresh_plan, submit_analysis, sync_analysis

LABELS = {'QUEUED': 'En attente', 'RUNNING': 'En cours', 'SUCCEEDED': 'Terminé', 'FAILED': 'Échec',
    'COMPLETED_WITH_ERRORS': 'Terminé avec erreurs', 'CANCELLED': 'Annulé', 'WAITING_ARTIFACT': 'Rapport requis',
    'WAITING_DATA': 'Preuves à compléter', 'NEEDS_DATA': 'Informations insuffisantes', 'READY': 'Prêt à analyser',
    'SKIPPED': 'Non exécuté : prérequis', 'TIMED_OUT': 'Délai dépassé'}


def context(**kwargs):
    return {'objectives': OBJECTIVES.items(), **kwargs}


def notice(request, text, status=400, connect=False):
    return render(request, 'delivery/notice.html', context(message=text, connect_backend=connect), status=status)


@django_identity
@require_GET
def dashboard(request):
    runs, cohorts = analytics(request.user)
    from django.db.models import Count, prefetch_related_objects
    repos = Repository.objects.filter(project__owner_user=request.user, project__owner_key__isnull=True).select_related('project').order_by('name')[:50]
    # Repository filter: frequent simulation runs used to push the real CI examples out of the 20 latest.
    repo_filters = [r for r in repos.annotate(run_count=Count('pipeline_runs')) if r.run_count]
    selected = next((r for r in repo_filters if str(r.pk) == request.GET.get('depot', '')), None)
    if selected:
        runs = list(selected.pipeline_runs.select_related('repository', 'commit').order_by('-created_at')[:20])
    else:
        runs = runs[:20]
    prefetch_related_objects(runs, 'jobs')
    counts = {'failed':sum(r.status in ('FAILED','TIMED_OUT','COMPLETED_WITH_ERRORS') for r in runs),
              'succeeded':sum(r.status == 'SUCCEEDED' for r in runs),
              'running':sum(r.status in ('QUEUED','RUNNING') for r in runs)}
    return render(request, 'delivery/dashboard.html', context(runs=runs, cohorts=cohorts, repositories=repos, counts=counts,
                  repo_filters=repo_filters, selected_repo=selected))


@sensitive_post_parameters()
@django_identity
@require_http_methods(['GET', 'POST'])
def create(request, repository_id):
    repo = get_object_or_404(Repository, pk=repository_id, project__owner_user=request.user, project__owner_key__isnull=True)
    form = _form(request, NewPipelineForm)
    commits = list(repo.commits.order_by('-committed_at', '-created_at')[:100])
    form.fields['commit'].widget = forms.Select(choices=[(str(c.pk), c.sha[:12] + ' · ' + display_text(c.message.splitlines()[0])[:100]) for c in commits])
    if request.method == 'GET':
        form.initial = {'repository': repo.pk, 'request_key': uuid.uuid4()}
    if request.method == 'POST' and form.is_valid():
        if form.cleaned_data['repository'] != repo.pk:
            raise Http404()
        if form.cleaned_data['commit'] not in {c.pk for c in commits}:
            form.add_error('commit', 'Choisissez un commit dans la liste bornée de ce dépôt.')
        else:
            try:
                run = new_pipeline(request.user, repo.pk, form.cleaned_data['commit'], form.cleaned_data['request_key'])
                return redirect('delivery:pipeline', pk=run.pk)
            except (ValidationError, PortalInputError):
                form.add_error(None, 'Création refusée : dépôt de simulation valide requis, demande identique ou nouvelle clé nécessaire.')
    return render(request, 'delivery/create.html', context(form=form, repository=repo), status=400 if request.method == 'POST' else 200)


BASE_MODEL_TAG = 'idp-qwen3-code-localization-base'


def item_has_findings(row):
    facts = (row.result or {}).get('facts')
    return isinstance(facts, dict) and bool(facts.get('findings'))


def clarify_result(row, card, explanation):
    """Display-only clarifications; the stored result and its conclusion are never changed."""
    if not row.result:
        return
    if row.analyzer == '1.02':
        snapshot = row.input_snapshot or {}
        runs, failures = snapshot.get('previous_runs'), snapshot.get('previous_failures')
        if type(runs) is int and type(failures) is int and runs > 0 and 0 <= failures <= runs:
            rate = round(100 * failures / runs)
            card['baseline'] = {'failures': failures, 'runs': runs, 'rate': rate}
            card['notice'] = ('Le modèle exploratoire est moins bon que le simple taux historique '
                              '(AP 0,524 contre 0,730). Référence à privilégier : '
                              f'{failures} échec(s) sur {runs} exécution(s) précédente(s) de ce dépôt ({rate} %).')
        for fact in card.get('facts', []):
            if fact['name'] == 'Niveau de risque':
                fact['name'] = 'Niveau de risque du modèle exploratoire (à ne pas utiliser seul)'
    shown, used = explanation.get('model') or '', card.get('model') or ''
    if used and shown and used != shown and card.get('source') == 'Explication IA':
        note = (f'Explication produite côté backend par le profil propre à l’analyse « {title(row.analyzer)} » ({used}). '
                f'Le profil {shown} affiché plus haut sert à la sélection et à l’orchestration.')
        if used.startswith(BASE_MODEL_TAG):
            note += ' Ce profil utilise le modèle de base Qwen3-4B, sans fine-tuning.'
        card['model_note'] = note


@django_identity
@require_GET
def pipeline(request, pk):
    run = owned_pipeline(request.user, pk)
    jobs = [{'job': j, 'label': LABELS[j.status], 'parents': [p.job_key for p in j.needs.all()]} for j in run.jobs.prefetch_related('needs').order_by('created_at')]
    rows = []
    for row in AnalysisRun.objects.filter(event__pipeline=run).select_related('event').order_by('analyzer', 'created_at'):
        spec = SPECS[row.analyzer]
        rendered = cards({row.analyzer: {'state': row.status, 'result': row.result}})[0]
        explanation = idea_explanation(row.analyzer, spec.objective, spec.engine)
        clarify_result(row, rendered, explanation)
        tidy_card(rendered, row.analyzer)
        rendered['error_text'] = error_text(row.error_code)
        rows.append({'row': row, 'title': title(row.analyzer), 'objective': OBJECTIVES[spec.objective],
                     'explanation': explanation,
                     'label': ('Terminé — aucune cause identifiée' if row.status == 'SUCCEEDED' and rendered.get('no_conclusion')
                               else 'Terminé — revue humaine requise' if row.status == 'SUCCEEDED' and rendered.get('review_required')
                               # The engine computed something but withholds a calibrated conclusion.
                               else 'Résultat partiel — validation statistique manquante'
                               if row.status == 'NEEDS_DATA' and (rendered.get('facts') or item_has_findings(row))
                               else LABELS[row.status]), 'limit': spec.limit, 'card': rendered,
                     # Dependency findings stay visible even when the scan is partial (NEEDS_DATA).
                     'findings': [{'package': f.get('package_id') or f.get('package'), 'advisory': f.get('evidence_id'),
                                   'severity': f.get('severity') or 'UNKNOWN', 'fixed': ', '.join(f.get('fixed_versions_declared') or []) or '—'}
                                  for f in ((row.result or {}).get('facts') or {}).get('findings', []) if isinstance(f, dict)][:50]})
    from delivery.objectives import objectives
    from supervisor.auto_trigger import auto_key
    agent_plan = run.investigations.filter(request_key=auto_key(run.pk), requested_by=request.user).first()
    latest_agent = run.investigations.filter(requested_by=request.user,
        summary__has_key='agentic_orchestrator').order_by('-created_at').first()
    backend_connected = bool(request.session.get('backend_authorization'))
    answer = build_answer(run, jobs, rows, latest_agent=latest_agent, auto_plan=agent_plan,
        backend_connected=backend_connected, can_ask=request.user.has_perm('prototype_lab.run_fixture'))
    evidence = run.evidence.order_by('-created_at')[:100]
    # Presentation of an already recorded 4.09 result; never infer a critical path.
    critical_jobs = set()
    keys = [row['job'].job_key for row in jobs]
    for item in reversed(rows):
        analysis = item['row']
        if analysis.analyzer == '4.09' and analysis.status == 'SUCCEEDED':
            path = critical_path(analysis.result or {})
            if path and all(keys.count(k)==1 for k in path):
                critical_jobs = set(path)
            break
    stage_labels = {'OBSERVE':'Observation CI','BUILD':'Compilation','TEST':'Tests',
        'DEPLOY':'Livraison','LINT':'Qualité du code','SECURITY':'Sécurité','PACKAGE':'Paquet',
        'CHECKOUT':'Préparation','INSTALL':'Dépendances'}
    for row in jobs:
        row['critical'] = row['job'].job_key in critical_jobs
        row['stage_label'] = stage_labels.get(row['job'].stage, 'Étape du workflow')
    return render(request, 'delivery/pipeline.html', context(run=run, status=LABELS[run.status], jobs=jobs, rows=rows,
        evidence=evidence, evidence_form=EvidenceForm(initial={'observed_at': timezone.now()}),
        proposal_form=ProposalForm(), interventions=run.interventions.all(), events=run.events.order_by('created_at'),
        ticket=ExecutionTicket.objects.filter(pipeline=run).first(),
        backend_connected=backend_connected, answer=answer,
        objectives=objectives(request.user, run.pk), agent_plan=agent_plan,
        live_snapshot=pipeline_snapshot(run, request.user), critical_jobs=sorted(critical_jobs)))


@django_identity
@require_GET
def pipeline_status(request, pk):
    return ui_response(pipeline_snapshot(owned_pipeline(request.user, pk), request.user))


@django_identity
@require_POST
def start(request, pk):
    try:
        queue_pipeline(request.user, pk)
    except ValidationError:
        return notice(request, 'Exécution refusée : seules les simulations en attente et autorisées peuvent démarrer.')
    return redirect('delivery:pipeline', pk=pk)


@django_identity
@require_POST
def cancel(request, pk):
    cancel_pipeline(request.user, pk)
    return redirect('delivery:pipeline', pk=pk)


@django_identity
@require_POST
def refresh(request, pk):
    run = owned_pipeline(request.user, pk)
    refresh_plan(request.user, pk)
    for row in AnalysisRun.objects.filter(event__pipeline=run, backend_run__isnull=False):
        sync_analysis(row)
    return redirect('delivery:pipeline', pk=pk)


@sensitive_post_parameters()
@django_identity
@require_POST
def upload(request, pk):
    owned_pipeline(request.user, pk)
    form = _form(request, EvidenceForm)
    if form.is_valid():
        try:
            import_evidence(request.user, pk, **form.cleaned_data, sensitive_values=_sensitive_values(request))
            refresh_plan(request.user, pk)
            return redirect('delivery:pipeline', pk=pk)
        except (ValidationError, PortalInputError):
            pass
    return notice(request, 'Preuve refusée : objet JSON public de moins de 192 Kio, type et date valides requis. Aucun secret.')


@django_identity
@require_GET
def evidence(request, pk):
    item = get_object_or_404(Artifact, pk=pk, pipeline__repository__project__owner_user=request.user,
                             pipeline__repository__project__owner_key__isnull=True)
    import hashlib
    if hashlib.sha256(encoded(item.payload)).hexdigest() != item.sha256:
        return notice(request, 'Empreinte de la preuve invalide.', status=409)
    return render(request, 'delivery/evidence.html', context(item=item, body=json.dumps(item.payload, ensure_ascii=False, indent=2)))


@django_identity
@require_POST
def submit(request, pk):
    row = get_object_or_404(AnalysisRun, pk=pk, event__pipeline__repository__project__owner_user=request.user,
                           event__pipeline__repository__project__owner_key__isnull=True)
    try:
        submit_analysis(request.user, request.session, pk)
    except AuthorizationUnavailable:
        return notice(request, 'Aucune autorisation backend utilisable dans cette session. Associez votre jeton personnel depuis Connexion backend. Vos projets restent accessibles.', status=403, connect=True)
    except BackendError as exc:
        message = {
            401: 'Le serveur 8005 refuse le jeton : il est invalide, expiré ou révoqué. Associez un jeton personnel valide.',
            403: 'Le serveur 8005 refuse cette opération pour votre autorisation. Un rôle autorisé par le backend est nécessaire ; aucun droit n’est accordé localement.',
            429: 'Le serveur 8005 limite temporairement les requêtes. Attendez avant de réessayer ; aucune analyse n’a été soumise par cette demande.',
        }.get(exc.status_code, 'Le serveur d’analyse 8005 ne répond pas correctement. Vérifiez le service avant de réessayer. Votre connexion Django et vos projets restent accessibles.')
        return notice(request, message, status=exc.portal_status, connect=exc.status_code in (401, 403))
    except (ValidationError, ValueError):
        return notice(request, 'Analyse non lancée : complétez les preuves indiquées ou vérifiez le contenu fourni.')
    return redirect('delivery:pipeline', pk=row.event.pipeline_id)


@sensitive_post_parameters()
@django_identity
@require_POST
def intervention(request, pk):
    owned_pipeline(request.user, pk)
    form = _form(request, ProposalForm)
    if form.is_valid():
        try:
            propose(request.user, pk, **form.cleaned_data)
            return redirect('delivery:pipeline', pk=pk)
        except (ValidationError, PortalInputError):
            pass
    return notice(request, 'Proposition refusée : titre public et preuve ACTION_PROPOSAL de ce pipeline requis.')


@django_identity
@require_GET
def objective(request, key):
    if key not in OBJECTIVES:
        raise Http404()
    specs = [s for s in SPECS.values() if s.objective == key]
    rows = AnalysisRun.objects.filter(event__pipeline__repository__project__owner_user=request.user,
        event__pipeline__repository__project__owner_key__isnull=True,
        analyzer__in=[s.identifier for s in specs]).select_related('event__pipeline__repository').order_by('-created_at')[:100]
    return render(request, 'delivery/objective.html', context(title=OBJECTIVES[key], specs=[{'spec': s, 'title': title(s.identifier)} for s in specs],
        rows=[{'row': r, 'title': title(r.analyzer), 'label': LABELS[r.status]} for r in rows]))


@django_identity
@require_GET
def trends(request):
    _, cohorts = analytics(request.user)
    return render(request, 'delivery/analytics.html', context(cohorts=cohorts))
