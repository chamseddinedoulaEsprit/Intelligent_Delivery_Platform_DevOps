# Sprint 1 — rapport (Claude Code) · statut : PARTIEL

- **Copie de travail** : `artifacts/agentic-orchestrator-production-review/isolated-copy/` (garde-fous réutilisés). Portail réel, backend 8005, analyseurs et runner **non modifiés**.
- **Fichiers** (10, +650/−7) : `.github/workflows/idp-ci.yml` (non poussé), `ci_integration/client.py`, `services.py`, `diagnostics.py`, `log_windows.py` (nouveau), `management/commands/import_runs.py` (nouveau), `test_sprint1.py` (nouveau), `measure_sprint1.py`. Diff : `artifacts/agentic-orchestrator-production-review/sprint1-diff.patch` (`git apply --check` OK sur la source du prototype pour la partie connecteur).
- **JUnit clé textuelle / ID numérique** : `junit-job-<id>` inchangé ; `junit-job-<clé>` accepté seulement si `idp-binding.json` prouve run_id, run_attempt, head_sha et job, ET si un seul job porte ce nom. Sinon `report_binding_unproven` → MISSING. Deux rapports pour un job → ambigu, refusé.
- **Logs** : fenêtres autour de `##[error]`, `FAILED`, `Traceback`, `E   `, ≤ 12 000 caractères, preuve dérivée `decisive_log_windows_v1` citant job/run/tentative/SHA ; log complet conservé.
- **WORKFLOW_DEFINITION** : lu au commit exact via `GitReader.read_file`, provenance `git_reader_workflow_v1` ; fichier absent → aucune preuve.
- **Import multi-runs** : `manage.py import_runs` (lecture seule, idempotent, `GH_T` uniquement, jamais affiché ni stocké — testé).
- **Tests** : suite complète **393 exécutés, 392 OK, 1 ignoré, 0 échec** ; dont 20 nouveaux (`ci_integration`: 70 exécutés, 70 OK, 0 ignoré). `check` : 0 problème. `makemigrations --check` : aucune migration.
- **Correctif revue Codex** : multiplicité JUnit refusée avant téléchargement.
- **Correctif revue Codex n°2 : marqueur E (≥ 3 espaces, avec horodatage) + tests YAML et jeton/exception**.
- **Correctif n°3 : test YAML sans dépendance, exécuté**.
- **Mesure `encode/httpx` run 37009481166 tentative 1** — AVANT : READY 3/16 (1.01, 3.03, 4.04 ; 1.01 et 3.03 grâce à des ajouts manuels antérieurs). APRÈS : mesuré le 2026-10-25, voir section Mesure APRÈS.
- **Seuil ≥ 8/16 non atteignable sur ce run** sans fabriquer de preuves : GitHub ne fournit pas COMPONENT_MAP, INCIDENT_HISTORY, OBSERVATIONS, IAC_RESOURCES, PIPELINE_STATES, METRIC_SERIES ; 1.02 est fermée après démarrage (PREDICTION_CLOSED).
- **Données** : réelles = run httpx, clone Git local ; synthétiques = fixtures API étiquetées des tests.
- **Limites** : liaison JUnit impossible pour les jobs matriciels (nom ≠ clé) → restent MISSING ; workflow `idp-ci.yml` jamais exécuté sur GitHub (`TEST_SETTINGS` à vérifier) ; METRIC_SERIES non produite par l'import (4.03).
- **Action utilisateur** : relire puis pousser `idp-ci.yml` dans votre dépôt pour obtenir JUnit/couverture/audit réels.

STOP — Sprint 1 terminé côté code ; mesure APRÈS disponible ci-dessous.

## Mesure APRÈS (exécutée le 2026-10-25, jeton fourni par l'utilisateur, non stocké)
- AVANT (ancien connecteur + ajouts manuels) : READY 1.01, 3.03, 4.04.
- APRÈS (nouvel import automatique du même run 37009481166, sans ajout manuel) : READY **1.01, 4.04, 4.09** ; WAITING_DATA 1.07, 2.02, 2.03, 4.02, 4.03.
- 1.01 utilise désormais automatiquement les fenêtres `decisive_log_windows_v1` ; 4.09 est débloquée par `WORKFLOW_DEFINITION` ; 3.03 n'est plus READY car le manifeste n'est pas importé automatiquement (événement `commit_created` absent de l'import). JUnit : `report_absent_or_ambiguous` (httpx ne publie pas de rapport).
