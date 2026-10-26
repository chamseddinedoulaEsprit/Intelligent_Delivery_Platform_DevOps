"""Display existing results without changing their conclusions or validators."""
import re
from .result_contract import engine_details, legacy_rows


def explicit_log_signals(log):
    """Separate literal error markers from the unchanged statistical ranking."""
    if not isinstance(log, str):
        return []
    lines = log[:196608].splitlines()
    hits = []
    for index, line in enumerate(lines):
        if re.match(r'^\s*(?:[\w.]*Error\b|[\w.]*Exception\b|ERROR\b|FATAL\b|FAILED\b)', line):
            start, end = max(0, index - 1), min(len(lines), index + 2)
            hits.append({'start_line': start + 1, 'end_line': end,
                         'excerpt': '\n'.join(lines[start:end])})
            if len(hits) == 3:
                break
    return hits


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
                    if isinstance(x, dict) and isinstance(x.get('statement'), str)][:10]
                if card['no_conclusion']:
                    card['summary'] = 'Traitement terminé, aucune cause identifiée. Les observations disponibles sont affichées ci-dessous ; aucune hypothèse n’est inventée.'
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
        output.append(card)
    return output
