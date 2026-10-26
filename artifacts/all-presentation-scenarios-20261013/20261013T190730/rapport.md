# Tests des scénarios de présentation

[FAIT] 48/48 scénarios exécutés via API authentifiée locale, séquentiellement. Données de démonstration déclarées ; aucun corpus de test fermé ouvert.

[FAIT] Comptes des tâches et résultats : {"tasks_completed": 48, "results_ok": 12, "results_needs_data": 21, "results_review_required": 13, "results_blocked": 2}

[FAIT] 48 résultats rejoués dans le gestionnaire de clic JavaScript par simulateur DOM hors réseau ; 0 erreurs d’affichage.

[FAIT] Correctif d’affichage validé et appliqué : quota HTTP 429, erreurs de tâche, résultats partiels, rejets et désaccords rendus visibles. Aucun statut backend changé en succès.

[FAIT] Limitation de quota rencontrée par le premier lanceur, corrigée dans le lanceur ; tâche déjà soumise récupérée par son identifiant sans la dupliquer. Original conservé dans original-3.03-unpinned.json.

[INTERPRÉTATION] Un needs_data sur entrée absente, couverture manquante ou prédiction non disponible est un comportement attendu, pas une erreur à masquer. Une tâche completed ne valide ni la précision ni la pertinence de la proposition.

[INCONNU] Aucun contrôle visuel en navigateur réel ; simulation DOM uniquement. La qualité sémantique des textes libres reste à revoir humainement.

## Alertes observées

- [FAIT] {"idea": "1.07", "scenario": "different", "issue": "model_specialist_disagreement"}
- [FAIT] {"idea": "1.07", "scenario": "empty", "issue": "blocked", "reason": "retrieved_requires_document_reference"}
- [FAIT] {"idea": "2.03", "scenario": "generic", "issue": "model_specialist_disagreement"}
- [FAIT] {"idea": "2.03", "scenario": "no-candidate", "issue": "model_specialist_disagreement"}
- [FAIT] {"idea": "4.04", "scenario": "cohort", "issue": "blocked", "reason": "unknown_evidence_reference"}

## Reproduction

`python -m model_workflow.test_all_presentation_scenarios` lance une NOUVELLE campagne consultative, avec appels Ollama et collecte réseau selon les scénarios.

`python -m model_workflow.check_all_scenario_rendering artifacts/all-presentation-scenarios-20261013/20261013T190730` rejoue les résultats conservés sans génération.

`python -m unittest discover -s tests_selected_presentation -v` ; `python -m pipeline_prototypes.run_integration_tests`.

[FAIT] Statut : prototypes consultatifs. Aucune exécution de remédiation déclenchée.
