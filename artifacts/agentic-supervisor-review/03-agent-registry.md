# Rôles et catalogue fermé

[FAIT] Le registre est dérivé de `delivery.registry.SPECS`, sans duplication des moteurs. Tous les rôles comportent quatre capacités. Les comptes ci-dessous sont comptés sur les 95 couples événement/capacité historiques, en lecture seule. Ils mesurent l'admissibilité des preuves, PAS la disponibilité d'un modèle ni le nombre de fonctionnalités opérationnelles.

| ID | Rôle | Événement | Artefacts requis | Moteur configuré | Preuves admissibles / candidats | Disponibilité réelle |
|---|---|---|---|---|---:|---|
| 1.01 | developer | job_failed | JOB_LOG | TF-IDF / règles | 3/3 | runtime_not_verified |
| 1.02 | developer | commit_created | GIT_DIFF_STATS | Modèle classique | 0/9 | runtime_not_verified |
| 1.04 | developer | tests_completed | TEST_EXECUTIONS | Règles de reruns | 0/8 | runtime_not_verified |
| 1.07 | developer | job_failed | JOB_LOG, INCIDENT_HISTORY | Recherche / profil configuré | 0/3 | runtime_not_verified |
| 2.01 | investigation | intervention_proposed | ACTION_PROPOSAL | Politique | 0/0 | runtime_not_verified |
| 2.02 | investigation | job_failed | OBSERVATIONS | Faits + explication | 0/3 | runtime_not_verified |
| 2.03 | investigation | job_failed | JOB_LOG, COMPONENT_MAP | Signatures / profil configuré | 0/3 | runtime_not_verified |
| 2.08 | investigation | intervention_proposed | ACTION_PROPOSAL, ACTION_POLICY | Politique / classement | 0/0 | runtime_not_verified |
| 3.03 | security | commit_created | DEPENDENCY_MANIFEST | OSV / règles | 0/9 | runtime_not_verified |
| 3.04 | security | release_requested | EXPECTED_CONFIG, OBSERVED_CONFIG | Diff structuré | 0/8 | runtime_not_verified |
| 3.05 | security | commit_created | IAC_RESOURCES | Règles / profil configuré | 0/9 | runtime_not_verified |
| 3.06 | security | tests_completed | GIT_DIFF, COVERAGE_REPORT | Diff + couverture | 0/8 | connector_unavailable |
| 4.02 | delivery | pipeline_completed | PIPELINE_STATES | Graphe | 0/8 | runtime_not_verified |
| 4.03 | delivery | pipeline_completed | METRIC_SERIES | Statistiques / profil configuré | 0/8 | runtime_not_verified |
| 4.04 | delivery | pipeline_completed | PIPELINE_HISTORY | Agrégations / profil configuré | 0/8 | runtime_not_verified |
| 4.09 | delivery | pipeline_completed | WORKFLOW_DEFINITION, JOB_TIMINGS | DAG + explication | 5/8 | runtime_not_verified |

La fonction `supervisor.registry.registry()` expose pour chacune : analyzer_id, agent_role, description, required_artifacts, supported_events, input_contract, output_contract, engine, permissions, timeout, availability, limitations. Les types viennent de `delivery.evidence_contracts.CONTRACTS`. Les permissions exigent le propriétaire Django ; une demande d'analyse passe par la session exacte et le POST 8005 existant. La disponibilité ne devient jamais vraie par simple présence dans ce registre.

## Outils

| Outil | Service réutilisé / rôle | Effet de bord |
|---|---|---|
| inspect_pipeline | owned_pipeline + états persistés bornés | Aucun |
| inspect_evidence | inspect_evidence phase 1 | Aucun |
| list_capabilities | capabilities + registre dérivé | Aucun |
| get_job_logs | Artifact JOB_LOG admissible du pipeline | Aucun |
| get_commit_diff | Artifact GIT_DIFF admissible du pipeline | Aucun |
| inspect_incident_history | Artifact INCIDENT_HISTORY admissible | Aucun |
| get_existing_analysis / inspect_analysis_result | AnalysisRun autorisé, contrôles backend et preuves actuelles | Aucun ; pas de sync |
| request_authorized_analysis | request_step → submit_analysis → worker console → 8005 | POST utilisateur explicite, réservation unique |
| validate_findings / summarize | Barrières internes du plan ; collecte des résultats vérifiés | Écriture de la coordination uniquement |

Les arguments sont des identifiants dans le pipeline autorisé, jamais un chemin, une commande ou un token. Les outils d'analyse de preuves restent séparés des propositions de remédiation ; aucune proposition n'est exécutée.
