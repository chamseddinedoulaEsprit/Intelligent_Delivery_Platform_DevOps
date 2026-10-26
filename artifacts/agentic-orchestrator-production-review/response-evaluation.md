# Évaluation des réponses

La porte implémentée vérifie cinq propriétés pour chaque étape : analyse
réussie et utilisable, identité exacte de l'analyse, citations dans le même
pipeline et toujours admissibles, digest SHA-256 du résultat, caractère
consultatif. Tout échec interdit la promotion du résultat dans la synthèse.
Les attentes de données donnent `NEEDS_DATA`; une invalidité donne `BLOCKED`.

L'évaluation n'attribue pas un score de groundedness artificiel. Le champ
`semantic_accuracy` vaut `NOT_EVALUATED` : validité des références et
vérité du texte sont des questions différentes. Pour la production, créer un
jeu annoté par humains, mesurer la fidélité des phrases aux preuves, les
causalités excessives, les abstentions correctes et l'utilité par rapport à
une baseline. Les seuils doivent être calibrés sur ces annotations.

Le validateur de sorties LLM de la démonstration contrôle déjà le schéma,
les nombres et certaines commandes. Il reste insuffisant pour prouver la
fidélité sémantique et doit être traité comme un filtre technique.

## Continuation (2026-10-25) — text guardrails and bounded revision

Added in `isolated-copy/devops_portal/` only:

- `supervisor/guardrails.py` (new): shared deterministic text gate — invented numbers (allowed transforms: ratio→percent, 2-decimal rounding), causal over-claims (FR/EN, negations allowed), commands/scripts, secret patterns (spec 11.4, 11.5, 11.7).
- `supervisor/evaluation.py`: every stored analysis text (`analysis.summary`, backend `model_output.explanation`) must pass the gate against the result facts; a violation sets `text_guardrails=false` and blocks promotion to the synthesis. Backend results are frozen, so no automatic re-request (`revision: not_available_for_frozen_backend_result`).
- `prototype_lab/llm_probe.py`: one targeted automatic revision for model explanations (violations + same facts + same schema), then `BLOCKED_AFTER_REVISION`; no loop; Ollama failure → `MODEL_UNAVAILABLE_OR_INVALID` safe fallback (spec 12).
- Tests: `supervisor/test_guardrails.py` (9) and 3 revision/fallback tests in `prototype_lab/tests.py`.

Results: full suite **373 tests run, 372 passed, 1 skipped, 0 failed** (`evidence/full-tests-continuation.log`); Django check 0 issues; `makemigrations --check`: no changes; `git diff --check` clean; patch: 9 files, 352 insertions, 24 deletions; `git apply --check` succeeds on the prototype source and fails on the main portal (files absent / divergent), unchanged from the previous review.

Still not done: semantic accuracy evaluation (human-annotated set, independent LLM judge), persisted extended state machine, safe parallelism, GitHub App tokens. **Decision unchanged: NON VALIDABLE for production; no change applied to the real portal, backend 8005 or analyzers.**
