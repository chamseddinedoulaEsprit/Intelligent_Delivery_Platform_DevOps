"""Display existing results without changing their conclusions or validators."""
def cards(results):
    output = []
    for idea, job in results.items():
        if not isinstance(job, dict):
            continue
        result = job.get('result') or {}
        card = {'id': idea, 'state': job.get('state'), 'error': job.get('error'), 'job_id': job.get('job_id'), 'summary': '', 'evidence': [], 'candidates': [], 'source': 'Règles / calcul', 'model': ''}
        if isinstance(result, dict):
            validation = result.get('validation', {})
            card['source'] = 'Explication IA' if validation.get('source') == 'llm' else 'Règles / calcul / gabarit'
            card['status'] = {'ok': 'Analyse disponible', 'needs_data': 'Données à compléter', 'error': 'Erreur à examiner'}.get(result.get('status'), result.get('status', ''))
            analysis = result.get('analysis') or {}
            facts = result.get('facts') or {}
            card['facts'] = [{'name': name, 'value': facts[key]} for key, name in {
                'failure_probability': 'Score exploratoire (non validé sur votre projet)',
                'risk_level': 'Niveau de risque', 'observed_status': 'Observation des reruns',
                'critical_path': 'Chemin critique calculé', 'total_s': 'Durée calculée (secondes)',
                'coverage_pct': 'Couverture des lignes modifiées (%)', 'gaps': 'Blocs non couverts',
                'findings': 'Constats', 'changes': 'Changements', 'policy': 'Contrôles de politique',
                'limitations': 'Limites du calcul', 'main_factors': 'Facteurs disponibles',
            }.items() if key in facts]
            card['summary'] = analysis.get('summary') or analysis.get('message') or analysis.get('pr_risk_summary') or ''
            card['caveats'] = analysis.get('caveats', [])
            card['candidates'] = facts.get('candidates', []) if idea == '1.01' else []
            card['evidence'] = result.get('evidence_ids', [])
            card['model'] = result.get('model', '')
            if idea == '1.01':
                card['notice'] = 'Suggestion de passage uniquement · F1 validation 0,507 / CV 0,250. Aucun diagnostic confirmé.'
            if idea == '1.04':
                card['notice'] = 'Causes possibles non confirmées ; les résultats de reruns ne prouvent pas une cause.'
            if idea == '1.02':
                card['notice'] = 'Modèle exploratoire inférieur à la baseline historique : AP 0,524 contre 0,730.'
            legacy = result.get('results', [])
            if legacy:
                row = legacy[0]
                card['status'] = row.get('status')
                card['model'] = row.get('profile', '')
                proposal = row.get('proposal') or {}
                card['summary'] = proposal.get('reason') or row.get('error') or 'Consultez les résultats et contrôles détaillés.'
        output.append(card)
    return output
