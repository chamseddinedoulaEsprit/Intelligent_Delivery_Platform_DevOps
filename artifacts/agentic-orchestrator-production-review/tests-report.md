# Tests et décision — 24 octobre 2026

Tous les tests ci-dessous ont été lancés sur `isolated-copy/devops_portal/`, avec l'interpréteur déjà installé dans `devops_portal/.venv` et `PYTHONPATH` pointant vers la racine du dépôt. Aucun test n'a été lancé contre la base réelle.

| Contrôle | Résultat réel |
|---|---|
| `manage.py test supervisor.tests --settings=prototype_lab.test_settings -v 1 --noinput` | 46 réussis, 0 ignoré, 0 échec |
| `manage.py test workflow console delivery supervisor ci_integration prototype_lab --settings=prototype_lab.test_settings -v 1 --noinput` | 361 exécutés : **360 réussis, 1 ignoré, 0 échec** ; 336,706 s |
| `manage.py makemigrations --check --dry-run --settings=prototype_lab.test_settings` | `No changes detected` |
| `manage.py check --settings=prototype_lab.test_settings` | 0 problème |
| `git diff --check` dans la copie isolée | 0 erreur |
| `git apply --check application-diff.patch` sur la source du prototype | Code retour 0 |
| Même contrôle sur la racine du dépôt | Code retour 1 : `portal/demo_settings.py` absent et `supervisor/services.py` divergent |

La première tentative de suite complète utilisait `portal.demo_settings` au lieu des paramètres de test, et une erreur de placement de variables dans l'évaluateur. Elle a échoué. Après correction, les 46 tests du Supervisor puis les 361 tests combinés ont réussi. Le journal de la suite finale est dans `evidence/full-tests-final.log`.

Le patch comporte cinq fichiers (135 insertions, 5 suppressions) : `portal/demo_settings.py`, `supervisor/evaluation.py`, `supervisor/services.py`, `supervisor/templates/supervisor/detail.html`, `supervisor/tests.py`. Aucune migration n'est proposée. La base SQLite du prototype source et sa copie avaient toutes deux l'empreinte SHA-256 `D708D6BA12F9EA72C869DF057A0E0E58EF31622BA770FCC560C59653F66E7585` après les tests. Le fichier `devops_portal/supervisor/services.py` du portail principal conserve l'empreinte `1ACABC0EE87E38F91C96957D0FE7218A9D4F41B84603796DCEACCEFA3E842F1B`.

**Décision : NON VALIDABLE pour une application en production.** Le patch ne s'applique pas directement au portail principal, et l'évaluation sémantique ainsi que les exigences de GitHub App et d'exploitation restent non vérifiées. La proposition est testée et révisable comme amélioration du prototype isolé.

## Reproduction

Depuis la racine du dépôt, en PowerShell :

```powershell
$env:PYTHONPATH = (Get-Location).Path
Push-Location 'artifacts/agentic-orchestrator-production-review/isolated-copy/devops_portal'
& 'C:\Users\chams\OneDrive\Bureau\projetPIDEV\Intelligent_Delivery_Platform_DevOps\devops_portal\.venv\Scripts\python.exe' -B manage.py test workflow console delivery supervisor ci_integration prototype_lab --settings=prototype_lab.test_settings -v 1 --noinput
& 'C:\Users\chams\OneDrive\Bureau\projetPIDEV\Intelligent_Delivery_Platform_DevOps\devops_portal\.venv\Scripts\python.exe' -B manage.py makemigrations --check --dry-run --settings=prototype_lab.test_settings
Pop-Location
```

Ces commandes utilisent une base SQLite de test en mémoire. Elles peuvent recréer une clé locale temporaire dans le `runtime` de la copie ; ce fichier doit être retiré avant partage du dossier.

## Continuation (2026-10-25) — text guardrails and bounded revision

Added in `isolated-copy/devops_portal/` only:

- `supervisor/guardrails.py` (new): shared deterministic text gate — invented numbers (allowed transforms: ratio→percent, 2-decimal rounding), causal over-claims (FR/EN, negations allowed), commands/scripts, secret patterns (spec 11.4, 11.5, 11.7).
- `supervisor/evaluation.py`: every stored analysis text (`analysis.summary`, backend `model_output.explanation`) must pass the gate against the result facts; a violation sets `text_guardrails=false` and blocks promotion to the synthesis. Backend results are frozen, so no automatic re-request (`revision: not_available_for_frozen_backend_result`).
- `prototype_lab/llm_probe.py`: one targeted automatic revision for model explanations (violations + same facts + same schema), then `BLOCKED_AFTER_REVISION`; no loop; Ollama failure → `MODEL_UNAVAILABLE_OR_INVALID` safe fallback (spec 12).
- Tests: `supervisor/test_guardrails.py` (9) and 3 revision/fallback tests in `prototype_lab/tests.py`.

Results: full suite **373 tests run, 372 passed, 1 skipped, 0 failed** (`evidence/full-tests-continuation.log`); Django check 0 issues; `makemigrations --check`: no changes; `git diff --check` clean; patch: 9 files, 352 insertions, 24 deletions; `git apply --check` succeeds on the prototype source and fails on the main portal (files absent / divergent), unchanged from the previous review.

Still not done: semantic accuracy evaluation (human-annotated set, independent LLM judge), persisted extended state machine, safe parallelism, GitHub App tokens. **Decision unchanged: NON VALIDABLE for production; no change applied to the real portal, backend 8005 or analyzers.**
