# Tests réellement exécutés — copie isolée

[FAIT] 261 tests : 260 réussis, 1 ignoré ; durée 315.363 s. Les 210 tests historiques sont conservés ; 51 tests nouveaux. L'ignoré concerne le symlink Windows déjà connu.

`all-tests.log` et `full-results.json` contiennent les résultats complets. `django-check.log` : aucun problème ; `migration-check.log` : aucune modification de schéma supplémentaire à générer.

## Reproduction PowerShell depuis la racine

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\agentic-supervisor-review\verify.py full
```

Le harnais utilise l'interpréteur existant et les sources sous `proposed/devops_portal`. Commande Django exécutée :

```text
manage.py test workflow console delivery supervisor --settings=supervisor.test_settings -v 2
```

Les tests utilisent SQLite en mémoire. `MIGRATION_MODULES={'supervisor': None}` crée les tables nouvelles via syncdb, sans exécuter la migration proposée. Les migrations historiques de Django/workflow/delivery s'exécutent uniquement sur cette base éphémère, jamais sur `runtime/portal.sqlite3`.

## Couverture vérifiée

- Authentification, accès direct A/B, propriétaire persistant, CSRF et refus des GET de soumission.
- Preuves manquantes, mauvais commit/provenance, extrait inventé, snapshot différent, contrôles backend absents.
- DAG, plafond de dix étapes, quinze appels, échéance, annulation, résultats partiels, absence de boucle de polling.
- Rejeu de request_key, réservation d'analyse unique, deux sessions, expiration/révocation, aucun remplacement par une autre session.
- Poste viewer refusé par l'autorité backend simulée ; aucun POST privilégié ajouté.
- Injection dans un log, outil inconnu, secret connu et sortie >64 Kio refusés.
- Désynchronisation 4.03 détectée sans modification de l'historique ni réexécution.
- LLM valide/invalide, outil inventé, modèle absent, autorisation manquante et repli déterministe, avec clients simulés.
- Parcours Git/runner simulé → plan → demande → worker existant → résultat vérifié → rendu Django.

## Limites des tests

Les réponses 8005 et LLM sont simulées. Aucun test réel de rôle contre 8005, aucune inférence Ollama, aucun score ML nouveau. Les tests web passent par le client Django, pas par un navigateur lancé sur le portail réel. Les scénarios sont des fixtures synthétiques explicites, jamais des données d'entraînement.

Les défauts du premier lot (types multiples dans le registre) et du test de worker (sauvegarde terminale omise par le test) ont été corrigés dans la copie. Le journal initial est conservé ; seul le lot final fait foi pour le diff.

Migration générée et cohérente avec les modèles, mais son application réelle n'a pas été testée : elle est interdite dans ce périmètre et reste à valider séparément. Les contentions multi-workers SQLite ne sont pas qualifiées comme garanties de production.
