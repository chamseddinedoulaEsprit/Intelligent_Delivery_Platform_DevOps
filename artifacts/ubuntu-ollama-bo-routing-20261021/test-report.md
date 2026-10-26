# Rapport de tests — copie isolée

- Tests ciblés `console + supervisor` : **87 réussis, 0 échoué**.
- Suite complète : **357 tests exécutés, 356 réussis, 1 ignoré, 0 échoué**.
- `makemigrations --check --dry-run` : **aucun changement détecté**.
- Appel réel Ollama : **4 profils acceptés**, un appel par BO, aucune autorisation d’exécution.
- Backend 8005, analyseurs et runner : **aucune modification**.

Les quatre tags ont été trouvés sur `127.0.0.1:11434`. Le test réel a soumis uniquement deux identifiants d’analyse par BO. Les quatre réponses ont respecté leur schéma et leurs empreintes de réponse ont été enregistrées dans le résultat de test. Aucun log, jeton ou contenu de preuve n’a été transmis.

Le contrôle Django `check --deploy` de la copie de démonstration signale quatre avertissements attendus liés à HTTP local (HSTS, redirection SSL, cookies sécurisés). Ils existaient dans le mode de démonstration et ne concernent pas ce diff.
