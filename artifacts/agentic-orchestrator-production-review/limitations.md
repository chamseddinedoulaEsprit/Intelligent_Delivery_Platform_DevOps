# Limites et risques

1. Le Supervisor conserve ses états historiques et son exécution séquentielle.
   Il n'y a pas de parallélisme agentique ni de boucle de révision implémentée.
2. Le nouvel évaluateur certifie des références et contrats, pas la vérité
   sémantique des explications ou la cause d'un échec.
3. Aucun accès GitHub App et aucun log du run réel refusé en HTTP 403 ne sont
   disponibles pour valider un diagnostic causal réel.
4. Aucun service PostgreSQL, file durable ni déploiement HTTPS n'a été testé.
5. Le patch incrémental s'applique à la copie source de la démonstration ; le
   portail principal a déjà un code différent. Une intégration distincte et
   des tests sur le portail principal seront nécessaires après approbation.
6. Le modèle BO2 reste un modèle de base employé avec prompt borné ; la
   qualité du fine-tuning ou de la localisation n'est pas revendiquée.

## Continuation (2026-10-25) — text guardrails and bounded revision

Added in `isolated-copy/devops_portal/` only:

- `supervisor/guardrails.py` (new): shared deterministic text gate — invented numbers (allowed transforms: ratio→percent, 2-decimal rounding), causal over-claims (FR/EN, negations allowed), commands/scripts, secret patterns (spec 11.4, 11.5, 11.7).
- `supervisor/evaluation.py`: every stored analysis text (`analysis.summary`, backend `model_output.explanation`) must pass the gate against the result facts; a violation sets `text_guardrails=false` and blocks promotion to the synthesis. Backend results are frozen, so no automatic re-request (`revision: not_available_for_frozen_backend_result`).
- `prototype_lab/llm_probe.py`: one targeted automatic revision for model explanations (violations + same facts + same schema), then `BLOCKED_AFTER_REVISION`; no loop; Ollama failure → `MODEL_UNAVAILABLE_OR_INVALID` safe fallback (spec 12).
- Tests: `supervisor/test_guardrails.py` (9) and 3 revision/fallback tests in `prototype_lab/tests.py`.

Results: full suite **373 tests run, 372 passed, 1 skipped, 0 failed** (`evidence/full-tests-continuation.log`); Django check 0 issues; `makemigrations --check`: no changes; `git diff --check` clean; patch: 9 files, 352 insertions, 24 deletions; `git apply --check` succeeds on the prototype source and fails on the main portal (files absent / divergent), unchanged from the previous review.

Still not done: semantic accuracy evaluation (human-annotated set, independent LLM judge), persisted extended state machine, safe parallelism, GitHub App tokens. **Decision unchanged: NON VALIDABLE for production; no change applied to the real portal, backend 8005 or analyzers.**
