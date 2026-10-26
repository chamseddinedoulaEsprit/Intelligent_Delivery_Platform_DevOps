# 05 — Matrice des 16 analyseurs

[FAIT] Comptes calculés sur les 86 artefacts, pas des scores de modèle. Aucun analyseur exécuté par le nouvel évaluateur de preuves.

| Analyzer ID | Trigger | Required Artifacts | Validation Rules | Current Coverage | Missing Data | Required Changes |
| --- | --- | --- | --- | --- | --- | --- |
| 1.01 | job_failed | JOB_LOG | log exact du job et tentative ; hash ; commit ; recoupement local | JOB_LOG:39 | provenance/version à examiner | contrat et contrôle ; aucun moteur modifié |
| 1.02 | commit_created | GIT_DIFF_STATS | run non démarré ; décision=created_at ; historique strictement antérieur, IDs recoupés, compte cohérent | GIT_DIFF_STATS:4 | provenance/version à examiner | contrat et contrôle ; aucun moteur modifié |
| 1.04 | tests_completed | TEST_EXECUTIONS | >=3 execution_id/attempt distincts, même test/commit/environnement/artifact/seed/order, dates | TEST_EXECUTIONS:0 | TEST_EXECUTIONS | contrat et contrôle ; aucun moteur modifié |
| 1.07 | job_failed | JOB_LOG, INCIDENT_HISTORY | log du job ; documents historiques disponibles avant événement ; aucun incident inventé | JOB_LOG:39, INCIDENT_HISTORY:0 | INCIDENT_HISTORY | contrat et contrôle ; aucun moteur modifié |
| 2.01 | intervention_proposed | ACTION_PROPOSAL | action et checks structurés, proposition exacte, date ; politique ne prédit pas un taux | ACTION_PROPOSAL:0 | ACTION_PROPOSAL | contrat et contrôle ; aucun moteur modifié |
| 2.02 | job_failed | OBSERVATIONS | observations du job disponibles avant échec ; causes non confirmées | OBSERVATIONS:3 | provenance/version à examiner | contrat et contrôle ; aucun moteur modifié |
| 2.03 | job_failed | JOB_LOG, COMPONENT_MAP | logs du job ; carte des composants horodatée ; pas de chemins exécutés | JOB_LOG:39, COMPONENT_MAP:0 | COMPONENT_MAP | contrat et contrôle ; aucun moteur modifié |
| 2.08 | intervention_proposed | ACTION_PROPOSAL, ACTION_POLICY | proposition exacte, candidats et politique présents ; classement ≠ efficacité | ACTION_PROPOSAL:0, ACTION_POLICY:0 | ACTION_PROPOSAL, ACTION_POLICY | contrat et contrôle ; aucun moteur modifié |
| 3.03 | commit_created | DEPENDENCY_MANIFEST | manifeste parsé sans réseau, versions exactes ; couverture transitive signalée | DEPENDENCY_MANIFEST:0 | DEPENDENCY_MANIFEST | contrat et contrôle ; aucun moteur modifié |
| 3.04 | release_requested | EXPECTED_CONFIG, OBSERVED_CONFIG | référence attendue distincte de l’état courant, reference_version ; provenance | EXPECTED_CONFIG:0, OBSERVED_CONFIG:0 | EXPECTED_CONFIG, OBSERVED_CONFIG | contrat et contrôle ; aucun moteur modifié |
| 3.05 | commit_created | IAC_RESOURCES | ressources normalisées horodatées, type/id ; moteur scoped inchangé | IAC_RESOURCES:0 | IAC_RESOURCES | contrat et contrôle ; aucun moteur modifié |
| 3.06 | tests_completed | GIT_DIFF, COVERAGE_REPORT | même commit, ensembles de lignes cohérents ; connecteur toujours indisponible | GIT_DIFF:4, COVERAGE_REPORT:0 | COVERAGE_REPORT | connecteur sécurisé hors phase |
| 4.02 | pipeline_completed | PIPELINE_STATES | états horodatés, source, edges typés, DAG ; import ≠ observation vérifiée | PIPELINE_STATES:0 | PIPELINE_STATES | contrat et contrôle ; aucun moteur modifié |
| 4.03 | pipeline_completed | METRIC_SERIES | cohorte et >=3 historiques antérieurs, nombres finis ; pas d’historique fabriqué | METRIC_SERIES:5 | provenance/version à examiner | contrat et contrôle ; aucun moteur modifié |
| 4.04 | pipeline_completed | PIPELINE_HISTORY | période semi-ouverte, annulations séparées, IDs/date/durée recoupés localement | PIPELINE_HISTORY:8 | provenance/version à examiner | contrat et contrôle ; aucun moteur modifié |
| 4.09 | pipeline_completed | WORKFLOW_DEFINITION, JOB_TIMINGS | workflow et mesures du même commit ; aucune durée manquante remplacée par zéro | WORKFLOW_DEFINITION:9, JOB_TIMINGS:5 | provenance/version à examiner | contrat et contrôle ; aucun moteur modifié |


[INTERPRÉTATION] Préparer l'admissibilité n'entraîne aucun appel automatique. 2.01/2.08/4.02 conservent leurs résultats partiels et besoins de données prédictives. 1.01 conserve F1 val0,507/CV0,250 et statut exploratoire. 1.02 ne devient pas meilleur que sa baseline grâce à une enveloppe. 1.04 n'apprend aucune cause. Les tests ML scellés restent fermés.
