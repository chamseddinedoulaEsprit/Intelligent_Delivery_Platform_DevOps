"""Answer-first presentation of a pipeline page. Display only: reads results already computed,
never calls an analyzer, never changes a result or a conclusion."""
import uuid

from django.conf import settings

FAILED_QUESTION = 'Pourquoi ce pipeline a-t-il échoué et quelles analyses le confirment ?'
SUCCESS_QUESTION = 'Comment se comporte la CI et quel enchaînement de jobs détermine la durée de ce workflow ?'
PENDING = ('QUEUED', 'RUNNING')
SHOWN = ('SUCCEEDED', 'FAILED', 'NEEDS_DATA', 'READY', 'QUEUED', 'RUNNING')

TRANSLATIONS = {
    'Exploratory model; no advantage demonstrated vs historical baseline.':
        'Modèle exploratoire : aucun avantage démontré par rapport au taux historique.',
    'Failure probability not validated for this application.':
        'Probabilité d’échec non validée pour cette application.',
    'Risk categories are product policy.': 'Les niveaux de risque sont une convention du produit.',
    'Supplied hypotheses remain unverified; causal confirmation requires a controlled intervention.':
        'Les hypothèses restent non vérifiées ; confirmer une cause demande une intervention contrôlée.',
}


ERRORS = {
    'backend_result_rejected': 'Résultat du backend refusé par le contrôle du portail.',
    'unknown_evidence_reference': 'Le résultat citait une preuve inconnue : il a été refusé par le portail (aucune preuve inventée n’est acceptée).',
    'backend_refused_unavailable_or_result_missing': 'Backend indisponible ou résultat absent.',
    'execution_contract_refused': 'Le résultat prétendait autoriser une exécution : refusé.',
}


def error_text(code):
    return ERRORS.get(code, code) if code else ''


def humanize(value):
    """Readable French text for list values instead of a raw Python list."""
    if isinstance(value, list):
        if not value:
            return 'aucun'
        if all(isinstance(item, str) for item in value):
            return ' · '.join(TRANSLATIONS.get(item, item) for item in value)
    if isinstance(value, str):
        return TRANSLATIONS.get(value, value)
    return value


def tidy_card(card, analyzer):
    for fact in card.get('facts', []):
        fact['value'] = humanize(fact['value'])
    if card.get('summary') in ERRORS:
        card['summary'] = ERRORS[card['summary']]
    card['caveats'] = [humanize(c) for c in card.get('caveats', [])]
    if analyzer == '1.01' and card.get('notice'):
        # Model metrics are useful to an auditor, not to read the answer: moved to technical details.
        card['tech_notice'], card['notice'] = card['notice'], ''


def _first(rows, analyzer):
    return next((item for item in rows if item['row'].analyzer == analyzer and item['row'].result), None)


def build_answer(run, jobs, rows, *, latest_agent=None, auto_plan=None, backend_connected=False, can_ask=False):
    failed = [item['job'] for item in jobs if item['job'].status in ('FAILED', 'TIMED_OUT')]
    if run.status == 'FAILED':
        headline = 'Le pipeline a échoué' + (f' au job « {failed[0].job_key} ».' if failed else '.')
    elif run.status == 'SUCCEEDED':
        headline = 'Le pipeline a réussi.'
    elif run.status in PENDING:
        headline = 'Le pipeline est en cours d’exécution.'
    else:
        headline = 'Pipeline ' + str(run.status).lower().replace('_', ' ') + '.'
    points = []
    log = _first(rows, '1.01')
    if log:
        signals, candidates = log['card'].get('log_signals') or [], log['card'].get('candidates') or []
        excerpt = signals[0]['excerpt'] if signals else candidates[0].get('excerpt', '') if candidates else ''
        if excerpt:
            points.append({'label': 'Ligne décisive du log', 'idea': '1.01', 'text': excerpt.strip()[:500], 'code': True})
    cause = _first(rows, '2.02')
    if cause and cause['card'].get('hypotheses'):
        top = cause['card']['hypotheses'][0]
        points.append({'label': 'Piste à vérifier (non confirmée)', 'idea': '2.02',
                       'text': f"{top['target']} — {top['statement']}"})
    path = _first(rows, '4.09')
    if path:
        value = next((f['value'] for f in path['card'].get('facts', []) if f['name'] == 'Chemin critique calculé'), None)
        if value:
            points.append({'label': 'Chemin critique', 'idea': '4.09',
                           'text': ' → '.join(value) if isinstance(value, list) else str(value)})
    agent = None
    if latest_agent is not None:
        data = latest_agent.summary.get('agentic_orchestrator') or {}
        final = data.get('final') or {}
        agent = {'pk': latest_agent.pk, 'finished': bool(data.get('finished')),
                 'summary': final.get('summary', ''), 'text': (final.get('text') or '')[:1500],
                 'source': final.get('source', '')}
    pending = run.status in PENDING or any(item['row'].status in PENDING for item in rows)
    waiting_plan = auto_plan is not None and not (auto_plan.summary.get('agentic_orchestrator') or {}).get('finished') \
        and auto_plan.steps.exclude(analyzer='').filter(status='WAITING_APPROVAL').exists()
    if waiting_plan:
        action = {'kind': 'open', 'pk': auto_plan.pk, 'label': 'Ouvrir le plan préparé par l’Agent'}
    elif agent and not agent['finished']:
        action = {'kind': 'open', 'pk': agent['pk'], 'label': 'Suivre l’analyse de l’Agent'}
    elif run.status in PENDING:
        action = None
    elif not backend_connected:
        action = {'kind': 'connect', 'label': 'Connecter le backend pour analyser'}
    elif can_ask and getattr(settings, 'IDP_AGENTIC_ORCHESTRATOR', False):
        label = ('Relancer une analyse avec l’Agent' if agent and agent['finished'] else
                 'Analyser cet échec avec l’Agent' if run.status == 'FAILED' else 'Analyser ce pipeline avec l’Agent')
        action = {'kind': 'ask', 'label': label,
                  'question': FAILED_QUESTION if run.status == 'FAILED' else SUCCESS_QUESTION,
                  'request_key': uuid.uuid4()}
    else:
        action = None
    results = [item for item in rows if item['row'].status in SHOWN]
    others = [item for item in rows if item['row'].status not in SHOWN]
    return {'headline': headline, 'points': points, 'agent': agent, 'action': action, 'pending': pending,
            'results': results, 'others': others}
