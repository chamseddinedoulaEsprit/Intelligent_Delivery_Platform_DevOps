# Intégration Sprint 3b dans la démo isolée

- Intégration : copie ciblée de `services.py`, `test_hybrid_excerpt.py`, `test_sprint3b.py` après échec du patch avec `--ignore-whitespace` ; contenu vérifié identique à la copie de revue.
- Correctif YAML : `test_sprint1.py` identique dans la démo et la copie de revue ; recherche locale puis dépôt source, échec explicite si absent ; aucun workflow copié et aucun skip ajouté.
- Tests : `ci_integration` démo **81/81 OK**, copie de revue **81/81 OK** ; suite complète démo **404 exécutés, 403 OK, 1 ignoré, 0 erreur** ([journal](../adsp-prototype-validation-final/evidence/full-tests-integration.log)).
- Contrôles précédents : `check` 0 problème, migrations aucun changement ; test réel httpx non exécuté (`GH_T` absent). Redémarrage : `devops_portal\.venv\Scripts\python.exe -B artifacts\adsp-prototype-validation-final\launch.py`.
