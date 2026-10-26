"""Selected presentation scenarios, not training/validation data or real history."""
from copy import deepcopy
from delivery_agents.catalog import SPECS
from delivery_agents.examples import example, NOW, PAST

SELECTED = tuple(sorted(key for key, spec in SPECS.items() if spec.selection == 'selected'))
HYBRID = {'1.01': 'failure-excerpt', '1.04': 'flaky-test', '3.06': 'change-coverage', '4.09': 'critical-path'}
SEVEN = {'1.02': 'predict-pipeline-failure', '2.01': 'evaluate-action', '2.02': 'root-cause-analysis',
         '2.08': 'rank-remediations', '3.03': 'scan-dependencies', '3.04': 'detect-config-drift', '4.02': 'propagate-risk'}
TITLES = {'1.01': 'Suggestion du passage décisif CI', '1.02': 'Prédiction des échecs de pipeline',
          '1.04': 'Instabilité observée des tests', '1.07': 'Recherche d’incidents similaires',
          '2.01': 'Risque des actions', '2.02': 'Hypothèses de cause de panne', '2.03': 'Localisation de panne',
          '2.08': 'Classement des remédiations', '3.03': 'Vulnérabilités des dépendances',
          '3.04': 'Dérives de configuration', '3.05': 'Mauvaises configurations IaC',
          '3.06': 'Couverture des changements', '4.02': 'Propagation entre pipelines',
          '4.03': 'Détection d’anomalies', '4.04': 'Analyse des comportements CI/CD', '4.09': 'Chemin critique'}


def scenario(key, label, inputs, purpose, origin='synthetic_demonstration'):
    return {'id': key, 'label': label, 'input': inputs, 'purpose': purpose, 'provenance': origin,
            'not_training_data': True, 'not_performance_evaluation': True}


def reruns(mixed=True, count=3):
    return {'decision_at': NOW, 'synthetic': True, 'test_attempts': [
        {'id': f'demo-{index}', 'test_id': 'demo_test', 'commit_id': 'demo-commit',
         'environment_id': 'demo-env', 'artifact_id': 'demo-artifact', 'seed': 42, 'order_id': 'fixed',
         'available_at': PAST, 'outcome': 'fail' if mixed and index == 1 else 'pass',
         'log': 'Démonstration : connection timeout' if mixed and index == 1 else 'Démonstration : test passed'}
        for index in range(count)]}


def scenarios(idea):
    if idea not in SELECTED:
        raise ValueError('only_selected_ideas_have_presentation_scenarios')
    base = example(idea)
    if idea == '1.01':
        rows = [('failure', 'Assertion dans un log', {'log': 'DÉMONSTRATION SYNTHÉTIQUE\nBuild started\nAssertionError: assertion failed\nTests failed\n'}, 'Observer la suggestion de passage ; aucun diagnostic confirmé.'),
                ('dependency', 'Échec de dépendance', {'log': 'DÉMONSTRATION SYNTHÉTIQUE\nResolving packages\nERROR: No matching distribution found for demo-package\nBuild stopped\n'}, 'Tester un autre mécanisme textuel sans label appris de famille.'),
                ('missing', 'Log absent', {'log': ''}, 'Vérifier needs_data sans inventer de passage.')]
    elif idea == '1.02':
        rows = [('small', 'Petit changement', {'files_changed': 2, 'commit_size': 20, 'previous_failure_rate': .05, 'previous_duration': 120}, 'Score exploratoire, pas une probabilité validée pour votre projet.'),
                ('large', 'Changement plus important', {'files_changed': 18, 'commit_size': 350, 'previous_failure_rate': .42, 'previous_duration': 620}, 'Comparer des entrées ; ne pas supposer le sens ni la qualité du score.'),
                ('missing', 'Données absentes', {}, 'Vérifier que le modèle ne prédit pas sans observations.')]
    elif idea == '1.04':
        rows = [('mixed', 'Reruns contradictoires', reruns(), 'Observer flaky_observed, causes non confirmées.'),
                ('stable', 'Trois passages réussis', reruns(False), 'Absence de contradiction observée, pas stabilité garantie.'),
                ('few', 'Un seul essai', reruns(count=1), 'Vérifier le minimum de trois reruns comparables.')]
    elif idea == '1.07':
        empty = deepcopy(base); empty['documents'] = []
        other = deepcopy(base); other['query_text'] = 'TLS certificate expired during handshake'
        rows = [('similar', 'Incident proche', base, 'Recherche dans l’historique fictif fourni.'),
                ('different', 'Autre symptôme', other, 'Observer la pertinence limitée des correspondances.'),
                ('empty', 'Historique vide', empty, 'Pas de correspondance inventée sans document.')]
    elif idea == '2.01':
        data = {k: deepcopy(base[k]) for k in ('decision_at', 'action', 'checks')}
        data['action'].update(destructive=False, reversible=True)
        safe = deepcopy(data); safe['checks'] = {k: True for k in ('preconditions', 'backup', 'restoration_test', 'scope_verified')}
        risky = deepcopy(safe); risky['action'].update(destructive=True, reversible=False)
        rows = [('checked', 'Contrôles fournis', safe, 'Niveau de politique visible, probabilité apprise inconnue.'),
                ('destructive', 'Action destructrice', risky, 'Comparer les contrôles de risque, sans exécuter.'),
                ('missing', 'Contrôles incomplets', {**data, 'checks': {}}, 'Distinguer manque de preuve et confiance dans le succès.')]
    elif idea == '2.02':
        data = {'decision_at': NOW, 'observations': [{'id': 'DEMO-E1', 'available_at': PAST,
                'service': 'demo-payment', 'text': 'Démonstration synthétique : mémoire élevée.', 'hypothesis_type': 'memory'}]}
        alternative = deepcopy(data); alternative['observations'].append({'id': 'DEMO-E2', 'available_at': PAST,
            'service': 'demo-network', 'text': 'Démonstration synthétique : délai réseau observé.', 'hypothesis_type': 'network'})
        rows = [('single', 'Une observation', data, 'Dossier sourcé, aucune cause confirmée.'),
                ('several', 'Plusieurs pistes', alternative, 'Observer plusieurs hypothèses possibles.'),
                ('empty', 'Aucune observation', {'decision_at': NOW, 'observations': []}, 'Pas d’explication causale inventée.')]
    elif idea == '2.03':
        unmatched = deepcopy(base); unmatched['logs'] = [{'id': 'demo-generic', 'text': 'Démonstration : generic timeout', 'available_at': PAST}]
        missing = deepcopy(base); missing['components'] = []
        rows = [('matching', 'Signature concordante', base, 'Localisation de configuration suggérée, pas causalité prouvée.'),
                ('generic', 'Symptôme générique', unmatched, 'Ne pas forcer une localisation sans signature.'),
                ('no-candidate', 'Aucun composant', missing, 'Observer l’abstention ou le manque de données.')]
    elif idea == '2.08':
        data = {k: deepcopy(base[k]) for k in ('decision_at', 'candidates', 'policy')}
        rejected = deepcopy(data); rejected['policy']['allowed_kinds'] = []
        rows = [('policy', 'Actions proposées', data, 'Ordre de politique seulement ; efficacité non mesurée.'),
                ('denied', 'Politique restrictive', rejected, 'Observer les exclusions, sans action exécutée.'),
                ('none', 'Aucun candidat', {**data, 'candidates': []}, 'Pas de classement appris ou de succès inventé.')]
    elif idea == '3.03':
        rows = [('pinned', 'Versions déclarées verrouillées', {'manifest_type': 'requirements.txt', 'manifest_text': 'requests==2.32.3\nFlask==3.0.3\n'}, 'Requêtes OSV réelles sur versions déclarées ; scan direct partiel.'),
                ('unpinned', 'Versions non résolues', {'manifest_type': 'requirements.txt', 'manifest_text': 'requests>=2\n'}, 'Vérifier needs_data et l’absence de faux scan propre.'),
                ('empty', 'Aucun paquet', {'packages': [], 'roots': [], 'dependencies': []}, 'Vérifier que l’absence de données ne signifie pas sécurité.')]
    elif idea == '3.04':
        initial = {'expected_config': {'replicas': 3, 'port': 8080}, 'current_config': {'replicas': 3, 'port': 8080}, 'reference_version': 'demo-reference'}
        changed = deepcopy(initial); changed['current_config']['replicas'] = 1
        approved = deepcopy(changed); approved['approved_changes'] = ['/replicas']
        rows = [('same', 'Configurations identiques', initial, 'Aucun écart dans le périmètre fourni.'),
                ('changed', 'Écart non adjudiqué', changed, 'Différence visible, autorisation inconnue.'),
                ('approved', 'Écart déclaré approuvé', approved, 'Une différence n’est pas nécessairement non autorisée.')]
    elif idea == '3.05':
        scoped = deepcopy(base); scoped['iac_resources'][0]['properties']['ingress'][0]['cidr'] = '10.0.0.0/24'
        unknown = deepcopy(base); unknown['iac_resources'] = [{'id': 'demo-custom', 'type': 'custom', 'properties': {}}]
        rows = [('public', 'SSH ouvert', base, 'Violation de règle sur une ressource synthétique.'),
                ('scoped', 'SSH restreint', scoped, 'Aucune violation de cette règle ; pas certification IaC.'),
                ('unsupported', 'Ressource hors périmètre', unknown, 'Périmètre non couvert explicitement signalé.')]
    elif idea == '3.06':
        rows = [('json', 'Couverture JSON à fournir', {'base': 'HEAD~1', 'head': 'HEAD', 'coverage_path': 'coverage.json'}, 'Fournir un vrai rapport lié au commit ; aucun rapport fabriqué.'),
                ('lcov', 'Couverture LCOV à fournir', {'base': 'HEAD~1', 'head': 'HEAD', 'coverage_path': 'coverage.info'}, 'Même calcul avec un rapport LCOV réel.'),
                ('no-change', 'Même révision', {'base': 'HEAD', 'head': 'HEAD', 'coverage_path': 'coverage.json'}, 'Aucun changement exécutable évalué ; needs_data possible.')]
    elif idea == '4.02':
        data = {k: deepcopy(base[k]) for k in ('decision_at', 'pipeline_graph')}
        soft = deepcopy(data)
        for edge in soft['pipeline_graph']['edges']: edge['kind'] = 'soft'
        cached = deepcopy(data); cached['pipeline_graph']['nodes']['test']['cached_input_valid'] = True
        rows = [('hard', 'Dépendances bloquantes', data, 'Portée et blocages calculés, pas probabilités aval.'),
                ('soft', 'Dépendances souples', soft, 'Portée potentielle distincte du blocage hard.'),
                ('cache', 'Entrée en cache valide', cached, 'Vérifier l’exception de cache dans la propagation.')]
    elif idea == '4.03':
        nominal = deepcopy(base); nominal['observed_value'] = 10
        absent = deepcopy(base); absent['history'] = []
        rows = [('anomaly', 'Écart marqué', base, 'Signal comparé à un historique fictif, pas incident prédit.'),
                ('normal', 'Dans la baseline', nominal, 'Valeur proche de l’historique fourni.'),
                ('missing', 'Historique absent', absent, 'Vérifier le nombre minimum de mesures comparables.')]
    elif idea == '4.04':
        failed = deepcopy(base); failed['runs'].append({'id': 'demo-failed', 'pipeline_type': 'build', 'status': 'failed', 'duration_min': 15, 'finished_at': PAST, 'available_at': PAST})
        duplicate = deepcopy(base); duplicate['runs'].append(deepcopy(duplicate['runs'][0]))
        rows = [('cohort', 'Succès et annulation', base, 'Comptes descriptifs, annulation distincte de l’échec.'),
                ('failure', 'Échec ajouté', failed, 'Comparer les cohortes synthétiques, pas une tendance réelle.'),
                ('duplicate', 'Run dupliqué', duplicate, 'Vérifier la déduplication descriptive.')]
    else:
        rows = [('ten', 'Dix runs publics demandés', {'repo': 'pytest-dev/pluggy', 'workflow': 'test.yml', 'runs': 10}, 'Collecte GitHub réelle, dépend de réseau/cache et comparabilité.'),
                ('three', 'Trois runs publics demandés', {'repo': 'pytest-dev/pluggy', 'workflow': 'test.yml', 'runs': 3}, 'Observer le faible nombre de mesures retenues.'),
                ('empty', 'Dépôt non fourni', {'repo': '', 'workflow': 'test.yml', 'runs': 10}, 'Vérifier needs_data sans inventer de durées.')]
    origin = 'requires_real_user_coverage' if idea == '3.06' else 'public_github_collection' if idea == '4.09' else 'declared_versions_from_repository' if idea == '3.03' else 'synthetic_demonstration'
    return [scenario(key, label, deepcopy(inputs), purpose, origin) for key, label, inputs, purpose in rows]


def attach_catalog(rows):
    output = []
    for row in rows:
        idea = row['id']
        if idea not in SELECTED: continue
        entries = scenarios(idea)
        route = '/analysis/' + (HYBRID.get(idea) or SEVEN.get(idea)) if idea in HYBRID or idea in SEVEN else '/api/agent-run'
        output.append({**row, 'selection': 'selected', 'presentation_title': TITLES[idea],
                       'scenarios': entries, 'presentation_endpoint': route,
                       'presentation_engine': 'hybrid' if idea in HYBRID else 'seven' if idea in SEVEN else 'profile',
                       'prototype': True})
    assert {row['id'] for row in output} == set(SELECTED)
    return output
