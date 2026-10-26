# Rapport final de revue — orchestrateur Agentic AI

**Décision : NON VALIDABLE pour la production.** Le contrôle structurel ajouté fonctionne sur la copie isolée, mais le diff ne s'applique pas directement au portail principal. L'évaluation sémantique des réponses, une GitHub App opérationnelle et les services d'exploitation restent hors de cette validation.

## État et changement

Le prototype disposait déjà du portail Django, des quatre rôles, du Supervisor, du registre fermé de seize capacités, des contrats de preuves, d'un connecteur GitHub Actions en lecture seule et d'un routage facultatif vers quatre profils Ollama. La proposition ajoute un évaluateur indépendant des rôles : il revalide l'admissibilité des preuves, l'identité de l'analyse, les citations, le digest SHA-256 et le caractère consultatif avant de promouvoir un résultat dans la synthèse. L'interface d'investigation montre la matrice des preuves et le statut de chaque réponse. La vérité sémantique est explicitement marquée `NOT_EVALUATED`.

Le patch modifie cinq fichiers dans `isolated-copy/devops_portal/` : `portal/demo_settings.py`, `supervisor/evaluation.py`, `supervisor/services.py`, `supervisor/templates/supervisor/detail.html` et `supervisor/tests.py`. Il comporte 135 insertions et 5 suppressions. Aucune migration n'est proposée et aucun analyseur, runner ou service backend 8005 n'a été modifié.

## Résultats contrôlés

- Suite combinée historique et nouvelle : **361 tests exécutés, 360 réussis, 1 ignoré, 0 échec**. Les 46 tests ciblés du Supervisor ont réussi.
- Django `check` : 0 problème. `makemigrations --check --dry-run` : aucune modification de modèle.
- `git diff --check` : 0 erreur. `git apply --check` : succès sur la source du prototype, échec sur le portail principal déjà divergent.
- SQLite du portail principal : `integrity=ok`, **86 artefacts**. SQLite du prototype source : `integrity=ok`, 11 artefacts. Les empreintes du code principal et de la base du prototype source ont été vérifiées après les tests.
- Les copies de `runtime/development-secret` et `runtime/portal.sqlite3` ont été retirées du dossier isolé après les tests. La base source reste intacte.

Le run GitHub Actions réel déjà documenté (`actions/hello-world-javascript-action`, run `24355267857`, tentative 1) n'a pas été réimporté dans cette revue. Ses métadonnées et son commit avaient été vérifiés auparavant ; les logs étaient refusés en HTTP 403 et aucun JUnit n'était publié. Aucune cause réelle n'est déduite ici. Les démonstrations des seize capacités utilisent des fixtures synthétiques identifiées.

## Limites déterminantes

L'évaluateur vérifie la cohérence technique, pas la fidélité du texte aux faits. La boucle de révision, le parallélisme sûr et les nouveaux états persistés restent à concevoir et tester. Le connecteur existant n'emploie pas encore une GitHub App avec jetons d'installation temporaires vérifiés. Aucune évaluation humaine ou comparaison à une baseline opérationnelle n'établit un gain DevOps. Le patch doit être adapté et revu sur une copie du portail principal avant toute demande d'application.

Voir [les tests](tests-report.md), [les limites](limitations.md), [le diff](application-diff.patch), [l'architecture](target-architecture.md), [la sécurité](security-review.md) et [le manifeste](manifest-sha256.json). **Aucune application au portail réel n'a été effectuée.**

## Continuation (2026-10-25) — text guardrails and bounded revision

Added in `isolated-copy/devops_portal/` only:

- `supervisor/guardrails.py` (new): shared deterministic text gate — invented numbers (allowed transforms: ratio→percent, 2-decimal rounding), causal over-claims (FR/EN, negations allowed), commands/scripts, secret patterns (spec 11.4, 11.5, 11.7).
- `supervisor/evaluation.py`: every stored analysis text (`analysis.summary`, backend `model_output.explanation`) must pass the gate against the result facts; a violation sets `text_guardrails=false` and blocks promotion to the synthesis. Backend results are frozen, so no automatic re-request (`revision: not_available_for_frozen_backend_result`).
- `prototype_lab/llm_probe.py`: one targeted automatic revision for model explanations (violations + same facts + same schema), then `BLOCKED_AFTER_REVISION`; no loop; Ollama failure → `MODEL_UNAVAILABLE_OR_INVALID` safe fallback (spec 12).
- Tests: `supervisor/test_guardrails.py` (9) and 3 revision/fallback tests in `prototype_lab/tests.py`.

Results: full suite **373 tests run, 372 passed, 1 skipped, 0 failed** (`evidence/full-tests-continuation.log`); Django check 0 issues; `makemigrations --check`: no changes; `git diff --check` clean; patch: 9 files, 352 insertions, 24 deletions; `git apply --check` succeeds on the prototype source and fails on the main portal (files absent / divergent), unchanged from the previous review.

Still not done: semantic accuracy evaluation (human-annotated set, independent LLM judge), persisted extended state machine, safe parallelism, GitHub App tokens. **Decision unchanged: NON VALIDABLE for production; no change applied to the real portal, backend 8005 or analyzers.**
