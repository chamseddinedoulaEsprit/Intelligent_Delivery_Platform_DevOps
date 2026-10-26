# Sprint 3b — observations dérivées et chaînage

- **Statut :** implémenté dans la copie isolée ; aucun changement du portail réel, des moteurs, du backend 8005 ou du runner.
- **Fichiers :** `devops_portal/ci_integration/services.py`, `devops_portal/ci_integration/test_sprint3b.py` ; [diff](../agentic-orchestrator-production-review/sprint3b-diff.patch).
- **Import :** un JOB_LOG complet est conservé ; pour un job en échec, jusqu'à trois lignes exactes issues uniquement des règles `generic_rule`/`generic_traceback` deviennent une preuve `OBSERVATIONS`.
- **Provenance :** référence au job, run, tentative, commit et SHA-256 de la preuve JOB_LOG ; producteur `hybrid_decisive_lines_v1_0_1` ; horodatage hérité du log source. Un savepoint protège l'import.
- **Chaînage vérifié :** 2.02 passe à `READY` sans changer son garde temporel ; 2.03 reste `WAITING_DATA` sans `COMPONENT_MAP`. Consultation seulement : `authorizes_execution=false`.
- **Tests :** `ci_integration` 81/81 OK ; suite complète 404 exécutés, 403 réussis, 1 ignoré (historique), 0 échec ; [journal](../agentic-orchestrator-production-review/evidence/full-tests-sprint3b.log).
- **Contrôles :** `manage.py check` : 0 problème ; `makemigrations --check --dry-run` : aucun changement ; diff limité à deux fichiers du connecteur, `git apply --reverse --check` OK.
- **Limites :** observations = suggestions de lignes, pas causes établies ; l'hybride a atteint Hit@1 36,36 % brut / 25 % dédupliqué sur le hold-out (N=11), sans preuve de généralisation.
