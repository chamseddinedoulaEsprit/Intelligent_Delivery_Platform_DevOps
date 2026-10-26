# Phase 2 — audit préalable

[FAIT] La barrière de phase 1 a été exécutée en lecture seule : les six sources appliquées correspondent aux SHA256 approuvés, SQLite est intègre, les 86 artefacts conservent des contenus correspondant à leur empreinte. Voir `phase1-gate.json`. Aucun contenu de session ni jeton n'a été exporté.

## Interfaces réelles réutilisées

| Source appliquée | Contrat et conséquence |
|---|---|
| `devops_portal/workflow/services/pipelines.py:32` | `owned_pipeline(user, run_id)` exige un compte actif et filtre par `Project.owner_user`, avec `owner_key IS NULL`. Réutilisé avant chaque lecture/action. |
| `devops_portal/delivery/services/provenance.py:149` | `inspect_evidence(user, run_id, artifact_id, *, analyzer=None, expected_job_id=None)` : propriétaire, artefact du pipeline, job éventuel puis contrôle de preuve ; aucune mutation. |
| `devops_portal/delivery/services/provenance.py:85` | `inspect_artifact(item, run, *, expected_job=None, analyzer=None, now=None)` interne : intégrité, contexte, contrat, provenance et temporalité. Ne remplace pas une vérification préalable de propriétaire. |
| `devops_portal/delivery/services/dispatch.py:92` | `capabilities(user, run_id)` : capacités par événement, preuves admissibles, raisons et moteur configuré/observé. La disponibilité du moteur reste non vérifiée. Aucune soumission. |
| `devops_portal/delivery/services/dispatch.py:27` | `assess(event, spec)` : entrée calculée depuis les preuves actuelles, identifiants, raisons structurées, rapports. Réutilisé pour vérifier la correspondance entrée/résultat. |
| `devops_portal/delivery/services/dispatch.py:129` | `submit_analysis(user, session, analysis_id)` : revalidation, jeton de cette session, GET catalogue, réservation puis `console.WorkflowRun` et liaison d'autorisation. Le worker existant effectue le POST réel. |
| `devops_portal/console/authorization.py:77` et `:111` | `bind_run` et `run_token` : session exacte, génération, utilisateur, demande et expiration de 900 secondes. Aucune duplication ni modification. |
| `devops_portal/console/management/commands/portal_worker.py:51` | Le worker conserve l'autorité du POST 8005 et ne réessaie pas un POST incertain. Il continue à fonctionner indépendamment de l'investigation. |
| `devops_portal/console/result_contract.py:44` | `result_error` vérifie les formats actuels et legacy ; complété par l'exigence de contrôles explicitement vrais dans le superviseur. |
| `devops_portal/delivery/services/dispatch.py:157` | `sync_analysis` écrit dans l'historique : volontairement NON appelé par le superviseur. |

## Responsabilités conservées

[FAIT] `workflow.PipelineRun`/`JobRun` décrivent une exécution ; `delivery.Artifact` décrit une preuve ; `WorkflowEvent` un événement ; `AnalysisRun` une capacité ; `console.WorkflowRun` une demande technique. Aucun de ces concepts n'est fusionné avec l'investigation.

[FAIT] Les 16 moteurs restent derrière les routes et politiques existantes. `delivery.registry.SPECS` demeure l'unique source du regroupement, des événements, des types de preuve et des limites métier. Le superviseur ne contient aucun calcul de chemin critique, classification ou modèle entraîné.

## Clients LLM examinés

[FAIT] `lab/llm.py:57` fournit `OllamaClient` ; `lab/llm.py:98` fournit `diagnose_llm`. Cette dernière boucle utilise les outils et fichiers du laboratoire, ses catégories et son propre audit. L'appeler directement contournerait le périmètre Django : elle n'est pas intégrée telle quelle.

[FAIT] `explainer_core/llm_client.py` fournit le parseur JSON strict et `FakeLLMClient`, réutilisables pour tester une sélection fermée sans entraînement.

[INCONNU] La consultation locale de `/api/tags` a échoué (`OllamaError`). Aucun modèle n'a été chargé ou téléchargé ; aucune inférence réelle n'est revendiquée. Voir `ollama-availability.json`.

## Anomalie préexistante

[FAIT] L'analyse 4.03 `467336c8b57348d78ed5d5849506415d` reste QUEUED et sa demande `65e4f85a313c413194de6c00a03c08c5` est completed. Détection en lecture seule. Le prototype signale leurs deux identifiants, ne les synchronise pas, ne relance rien et propose une réconciliation distincte.

## Choix de persistance

[INTERPRÉTATION] Option A, détourner `AnalysisRun` ou `WorkflowRun`, confondrait coordination, moteur et autorisation et rendrait l'historique des étapes fragile. Option B retenue : deux modèles minimaux `Investigation` et `InvestigationStep`, dans une nouvelle application Django `supervisor`. Leur migration est une proposition séparée, jamais appliquée au portail ni exécutée pour les nouveaux modèles pendant les tests.
