# Contrats par capacité et limites

Ce catalogue reprend les idées de l’idéation. Il distingue l’objectif visé du périmètre effectivement programmé dans v2.

| ID | Sources / unité correcte | Prototype v2 et limite |
|---|---|---|
| 1.01 | Job échoué, texte de log disponible, catégorie annotée | TF-IDF + régression logistique entraînable; taxonomie et abstention à définir avec l’équipe |
| 1.02 | Run juste avant lancement, diff/config/état runner/historique antérieur | Baseline spécifique entraînable; aucune durée finale ou gravité future comme entrée |
| 1.03 | Incident et événements de restauration, cas ouverts censurés | Non implémenté : nécessite modèle de survie et définitions restauration/clôture |
| 1.04 | Tentatives par test, commit et environnement comparables | Recherche de résultats pass/fail différents; signal de suspicion, pas confirmation de flaky |
| 1.07 | Requête de logs et documents historiques datés | Recherche TF-IDF locale, filtrage de disponibilité et retrait de l’incident courant; pas d’embeddings ni causalité |
| 1.09 | Commits candidats et expériences de reproduction | Non implémenté : git bisect / classement de candidats à construire |
| 1.08 | Cas historiques et solutions sourcées | Réutilise la recherche, renvoie seulement les corrections historiques; pas de génération/application de patch |
| 2.01 | Action candidate précise, restauration et dommages séparés | Non implémenté : besoin d’historique d’actions et de deux résultats distincts |
| 2.02 | Observations datées avec références de preuves | Dossier chronologique déterministe; aucune cause confirmée générée |
| 2.03 | Télémétrie par composant, traces et graphe versionné | Non implémenté : initiateur à distinguer des composants affectés |
| 2.07 | Action précise et environnement isolé / plan réel | Non implémenté : aucun classificateur ne prétend simuler une action |
| 2.06 | Action de rollback précise, version cible et restauration observée | Baseline entraînable après historique réel; ne remplace jamais les préconditions 3.12 |
| 2.11 | Recommandations affichées, décision, motif, résultat et version | Résumé des feedbacks fournis; pas d’apprentissage de politique ni de récompense d’acceptation |
| 3.01 | Déploiement après tests, incident post-déploiement défini | Baseline distincte de 1.02; résultats de tests déjà disponibles autorisés |
| 3.02 | Module modifié, exposition et défaut ultérieur confirmé | Baseline module entraînable; attribution de défaut et horizon doivent être validés |
| 3.03 | Dépendances identifiées et advisories datés | Correspondance locale des versions exactes seulement; pas de scan complet ni ranges OSV, aucune garantie de sécurité |
| 3.04 | État attendu/versionné et état observé | Diff de configurations imbriquées et chemins approuvés/ignorés; danger de l’écart à arbitrer |
| 3.05 | Sortie datée d’un vrai scanner IaC | Consomme des findings importés; ne scanne pas lui-même du Terraform ni n’installe Checkov |
| 3.12 | Préconditions avec preuves et dates d’expiration | Prêt pour revue / non prêt / inconnu; pas de probabilité de restauration |
| 3.06 | Lignes exécutables modifiées et couverture du même artefact/run | Jointure exacte lignes modifiées/couvertes; assertions et couverture de branches non évaluées |
| 4.01 | Livraison/tâches, progression et durée restante datée | Non implémenté : distributions de durées et simulation de ressources à développer |
| 4.02 | Graphe orienté, liens et état aval | Portée potentielle uniquement; pas de prédiction chiffrée de retard ou multiplication de probabilités |
| 4.03 | Baseline antérieure comparable, observation numérique courante | Médiane/MAD, seuil de déviation; pas de probabilité d’incident, saisonnalité/déduplication à ajouter |
| 4.04 | Population/période explicites et types de pipelines | Comptes et médianes par type; pas de clustering arbitraire ni preuve de problème causal |
| 4.05 | Contrat SLA, checkpoint et distribution de fin 4.01 | Non implémenté : dériver du modèle temporel cohérent quand il existe |
| 4.09 | DAG entier et durées non négatives | Plus long chemin global, toutes composantes; cycles rejetés, pas de contraintes ressources/calendrier |
| 4.10 | Graphe et source incidente | Nœuds aval potentiels, source exclue même avec cycle; impact réel et ownership à vérifier |

## Contrats d’entraînement disponibles

Tous requièrent `entity_id`, `group_id`, `decision_at`, `features_available_at`, `label_available_at`, la cible et leurs features propres. Les timestamps ne prouvent pas que les features ont été correctement reconstruites : un audit humain de leur disponibilité réelle reste nécessaire.

| ID | Features | Cible |
|---|---|---|
| 1.01 | log_text | failure_category (taxonomie annotée; aucun diagnostic final dans le log d’entrée) |
| 1.02 | changed_files, prior_module_failure_rate, runner_load, workflow_changed, dependency_changes | run_failed (0/1, statut terminal selon contrat) |
| 3.01 | changed_files, test_failure_count, changed_line_coverage_pct, prior_deployment_failure_rate, config_diff_count | post_deploy_incident (0/1, horizon défini) |
| 3.02 | module_churn, prior_confirmed_defect_rate, complexity_delta, changed_line_coverage_pct | confirmed_module_defect (0/1, attribution et observation complète) |
| 2.06 | rollback_test_age_hours, schema_change_count, prior_rollback_restoration_rate, incident_age_min | service_restored (0/1, critères de santé et fenêtre définis) |

La forme CSV ne contient pas tous les éléments métier pour vérifier l’identité de l’action, la version du graphe, les horizons et les politiques : garder leurs références dans les systèmes sources et décider ce qui doit être ajouté avant un usage réel.

## Contraintes v2.1

Extension après troisième audit : cibles binaires strictement 0/1 ; `affected_versions` liste de chaînes et date advisory validée ; tri des observations en UTC. Pour 3.04, chemins JSON Pointer exacts, objets vides et absent/null distingués, tableaux atomiques. Pour 3.12, `decision_at`, contexte `{environment,artifact,procedure}` et preuves du même contexte satisfaisant `observed_at <= available_at <= decision_at < valid_until` sont nécessaires. Voir `lab/README.md` pour la convention complète.

Les résolutions de 1.08 portent `resolution_available_at`. La référence 3.04 porte `reference_version`. Les preuves 3.12 portent un booléen strict, une identité et `valid_until`. Les runs 4.04 portent `finished_at`; la période suit la convention semi-ouverte `[début, fin)`. Tous ces instants comportent un fuseau.

Entraînement : `--dataset-as-of` limite aussi la maturité des labels du test. L’inférence exige un modèle disponible à l’instant de décision; une version créée après cet instant est refusée. Les données et calculs de features fournis restent non vérifiés; ni les empreintes ni la chronologie ne prouvent leur justesse.
