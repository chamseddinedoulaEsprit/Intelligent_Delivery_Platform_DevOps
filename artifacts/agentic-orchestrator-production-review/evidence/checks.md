# Contrôles en lecture seule

- Source du patch : `artifacts/adsp-prototype-validation-final/demo/`.
- `git apply --check` sur cette source : code 0.
- `git apply --check` sur la racine du dépôt : code 1 ; `devops_portal/portal/demo_settings.py` absent et contexte de `devops_portal/supervisor/services.py` divergent.
- `git diff --check` de la copie isolée : code 0.
- `makemigrations --check --dry-run` : `No changes detected`.
- `manage.py check` : aucun problème.
- Patch SHA-256 : `4B20EF7FD5E8CCFD6AF7C155C5BF8AF98EBEEAF3120BDDF96073E123E346CD8E`.
- Base SQLite du portail principal : `integrity=ok`, 86 artefacts ; SHA-256 `5914631C08A370B81DC5797A30E4981BBC97C3E86AAFFCD29C0EF4FD0D3D4E90`.
- Base SQLite source du prototype : `integrity=ok`, 11 artefacts ; SHA-256 `D708D6BA12F9EA72C869DF057A0E0E58EF31622BA770FCC560C59653F66E7585`.
- Fichier `devops_portal/supervisor/services.py` du portail principal : SHA-256 `1ACABC0EE87E38F91C96957D0FE7218A9D4F41B84603796DCEACCEFA3E842F1B`.
- Fichiers copiés `runtime/development-secret` et `runtime/portal.sqlite3` : retirés du seul dossier `isolated-copy` après la suite complète.

La suppression récursive proposée de `.git`, de tout `runtime` et de l'ancien journal de tests a été refusée par la revue automatique, car sa portée dépassait les deux fichiers sensibles à nettoyer. Ces dossiers ont été conservés ; `.git` et `runtime` sont exclus du manifeste SHA-256. Aucun dossier du portail réel n'a été supprimé.
