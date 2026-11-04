"""Display existing results without changing their conclusions or validators."""
import re
from .result_contract import engine_details, explanation_refused, legacy_rows, refusal_reason


def explicit_log_signals(log):
    """Separate literal error markers from the unchanged statistical ranking."""
    if not isinstance(log, str):
        return []
    lines = log[:196608].splitlines()
    hits = []
    for index, line in enumerate(lines):
        # GitHub Actions prefixes each log line with an ISO timestamp; it is skipped, never interpreted.
        if re.match(r'^\s*(?:\d{4}-\d\d-\d\dT[\d:.]+Z\s+)?(?:##\[error\])?\s*'
                    r'(?:[\w.]*Error\b|[\w.]*Exception\b|ERROR\b|FATAL\b|FAILED\b)', line):
            start, end = max(0, index - 1), min(len(lines), index + 2)
            hits.append({'start_line': start + 1, 'end_line': end,
                         'excerpt': '\n'.join(lines[start:end])})
            if len(hits) == 3:
                break
    return hits


def computed_data(result):
    """Engine output of a profile-format result (results[0].specialist.computed.data), else {}."""
    rows = result.get('results') if isinstance(result, dict) and isinstance(result.get('results'), list) else []
    row = rows[0] if len(rows) == 1 and isinstance(rows[0], dict) else {}
    specialist = row.get('specialist') if isinstance(row.get('specialist'), dict) else {}
    computed = specialist.get('computed') if isinstance(specialist.get('computed'), dict) else {}
    return computed.get('data') if isinstance(computed.get('data'), dict) else {}


def critical_path(result):
    """The critical path computed by 4.09, whichever result format the backend route returned."""
    facts = result.get('facts') if isinstance(result, dict) and isinstance(result.get('facts'), dict) else {}
    path = facts.get('critical_path') or computed_data(result).get('path')
    return path if isinstance(path, list) and all(isinstance(k, str) for k in path) else []


RISK_TIERS = {'bounded': 'borné (contrôles satisfaits)', 'high': 'élevé', 'unknown': 'inconnu (contrôles incomplets)'}
REJECTION_REASONS = {'environment_not_allowed': 'environnement non autorisé', 'kind_not_allowed': 'type d’action non autorisé',
                     'parameter_not_allowed': 'paramètre non autorisé', 'approval_required': 'approbation requise'}


def _data(facts, key):
    block = facts.get(key) if isinstance(facts.get(key), dict) else {}
    return block.get('data') if isinstance(block.get('data'), dict) else {}


def policy_facts(idea, facts):
    """Readable facts for engines that return nested policy/graph blocks (2.01, 2.08, 4.02). Display only."""
    out = []
    if idea == '2.01':
        data = _data(facts, 'policy')
        if data.get('risk_tier'):
            out.append({'name': 'Niveau de risque de l’action', 'value': RISK_TIERS.get(data['risk_tier'], data['risk_tier'])})
        if isinstance(data.get('evidence_completeness'), (int, float)):
            out.append({'name': 'Contrôles renseignés', 'value': f"{round(100 * data['evidence_completeness'])} %"})
    elif idea == '2.08':
        data = _data(facts, 'policy_ranking')
        ranked = [r.get('id') for r in data.get('ranked', []) if isinstance(r, dict) and r.get('id')]
        rejected = [f"{r.get('id')} ({', '.join(REJECTION_REASONS.get(x, x) for x in r.get('reasons', []))})"
                    for r in data.get('rejected', []) if isinstance(r, dict) and r.get('id')]
        if ranked:
            out.append({'name': 'Actions admissibles, par ordre de préférence', 'value': ranked})
        if rejected:
            out.append({'name': 'Actions refusées par la politique', 'value': rejected})
    elif idea == '4.02':
        data = _data(facts, 'deterministic_propagation')
        if data.get('blocked_by_hard_dependencies') is not None:
            out.append({'name': 'Bloqués par une dépendance forte', 'value': data['blocked_by_hard_dependencies']})
        if data.get('potentially_affected') is not None:
            out.append({'name': 'Potentiellement touchés', 'value': data['potentially_affected']})
    return out


def cards(results):
    output = []
    for idea, job in results.items():
        if not isinstance(job, dict):
            continue
        result = job.get('result') or {}
        card = {'id': idea, 'state': job.get('state'), 'error': job.get('error'), 'job_id': job.get('job_id'), 'summary': '', 'evidence': [], 'candidates': [], 'source': 'Règles / calcul', 'model': ''}
        if isinstance(result, dict):
            card.update(engine_details(result, idea))
            card['status'] = {'ok': 'Analyse disponible', 'needs_data': 'Données à compléter', 'error': 'Erreur à examiner'}.get(result.get('status'), result.get('status', ''))
            analysis = result.get('analysis') if isinstance(result.get('analysis'), dict) else {}
            facts = result.get('facts') if isinstance(result.get('facts'), dict) else {}
            card['facts'] = [{'name': name, 'value': facts[key]} for key, name in {
                'failure_probability': 'Score exploratoire (non validé sur votre projet)',
                'risk_level': 'Niveau de risque', 'observed_status': 'Observation des reruns',
                'critical_path': 'Chemin critique calculé', 'total_s': 'Durée calculée (secondes)',
                'coverage_pct': 'Couverture des lignes modifiées (%)', 'gaps': 'Blocs non couverts',
                'findings': 'Constats', 'changes': 'Changements', 'policy': 'Contrôles de politique',
                'limitations': 'Limites du calcul', 'main_factors': 'Facteurs disponibles',
            }.items() if key in facts]
            card['summary'] = analysis.get('summary') or analysis.get('message') or analysis.get('pr_risk_summary') or analysis.get('explanation') or ''
            card['caveats'] = analysis.get('caveats', [])
            card['candidates'] = facts.get('candidates', []) if idea == '1.01' else []
            card['evidence'] = result.get('evidence_ids', [])
            if idea == '1.01':
                card['notice'] = 'Suggestion de passage uniquement · F1 validation 0,507 / CV 0,250. Le score classe les passages ; il ne mesure pas la certitude du diagnostic.'
                card['log_signals'] = explicit_log_signals(facts.get('log'))
            if idea == '2.02':
                card['no_conclusion'] = (result.get('status') == 'ok' and not facts.get('candidate_services')
                    and not facts.get('candidate_types') and not analysis.get('root_cause_service')
                    and not analysis.get('root_cause_type'))
                card['observations'] = [x['statement'] for x in facts.get('observations', [])
                    if isinstance(x, dict) and isinstance(x.get('statement'), str)
                    and not x.get('hypothesis_type')][:10]
                # Candidate hypotheses are shown apart from observed facts, always as unconfirmed.
                card['hypotheses'] = [{'statement': x['statement'], 'target': x.get('service', ''),
                                       'type': x.get('hypothesis_type', '')}
                                      for x in facts.get('observations', [])
                                      if isinstance(x, dict) and x.get('hypothesis_type')
                                      and isinstance(x.get('statement'), str)][:5]
                if card['hypotheses'] and not card['no_conclusion']:
                    card['summary'] = ('Piste(s) à vérifier, dérivée(s) des preuves : aucune cause n’est confirmée. '
                                       'Vérifiez chaque piste avant toute correction.')
                if card['no_conclusion']:
                    card['summary'] = 'Traitement terminé, aucune cause identifiée. Les observations disponibles sont affichées ci-dessous ; aucune hypothèse n’est inventée.'
            readable = policy_facts(idea, facts)
            if readable:   # replace the raw nested block by its readable facts
                card['facts'] = [f for f in card['facts'] if f['name'] != 'Contrôles de politique'] + readable
            if idea == '4.09' and not facts.get('critical_path'):
                # Profile-format result (generic agent route): show the engine's computed DAG data.
                data = computed_data(result)
                if data.get('path'):
                    card['facts'].append({'name': 'Chemin critique calculé', 'value': data['path']})
                if isinstance(data.get('duration_min'), (int, float)):
                    card['facts'].append({'name': 'Durée du chemin critique (minutes)', 'value': data['duration_min']})
            if idea == '1.04':
                card['notice'] = 'Causes possibles non confirmées ; les résultats de reruns ne prouvent pas une cause.'
            if idea == '1.02':
                card['notice'] = 'Modèle exploratoire inférieur à la baseline historique : AP 0,524 contre 0,730.'
            legacy = legacy_rows(result, idea)
            if legacy:
                row = legacy[0]
                card['status'] = row.get('status')
                proposal = row.get('proposal') or {}
                card['summary'] = proposal.get('reason') or row.get('error') or 'Consultez les résultats et contrôles détaillés.'
                if explanation_refused(row):
                    card['status'] = 'computed'
                    card['summary'] = 'Résultat calculé par le moteur. L’explication du modèle a été écartée.'
                    card['notice'] = ('Explication du modèle refusée par le garde-fou du backend (' + refusal_reason(row) + '). '
                                      'Les valeurs affichées sont celles du calcul du moteur, sans texte du modèle.')
        output.append(card)
    return output
