# Guardrails v2 + deterministic fallback — report (Claude Code)

**Why.** The LLM judge was rejected (kappa 0.04; 3 of 4 unfaithful explanations judged faithful), and the v1
guardrails blocked none of the 4 unfaithful explanations of the calibration set. No human reviewer is available,
so correctness must be enforced automatically.

**What changed** (isolated copy, then copied to the demo — content identical):
- `supervisor/guardrails.py` — new deterministic checks against the STRUCTURED facts:
  `count_mismatch` (numbers incl. words like « trois » vs size of findings/matches/observations/builds),
  `comparison_contradiction` (« the value is below/above the threshold » vs value and threshold),
  `empty_result_misstated` (every result list empty but the text does not say so),
  causal attribution (« à cause de », « confirmée par » except evidence-ID citations, « confirme l'absence »).
- `prototype_lab/llm_probe.py` — when the model's text fails the guardrails after its single revision, or the model
  is unavailable, the user receives a **deterministic explanation** built only from values copied from the engine
  result (status `DETERMINISTIC`), never the refused text.
- Tests: 5 structural guardrail tests; fallback test proving the deterministic text passes the same guardrails on
  all 64 lab scenarios; updated refusal tests. Isolated copy: supervisor + prototype_lab 122/122 OK.
  Demo full suite after integration: **410 run, 409 OK, 1 skipped (historical), 0 failure**
  (`artifacts/adsp-prototype-validation-final/evidence/full-tests-guardrails-v2.log`).

**Measured** (no model call; reference labels by CLAUDE, an LLM, see `artifacts/judge-calibration/claude_labels.json`):

| Reference label | N | v1 blocked | v2 blocked |
|---|---:|---:|---:|
| UNFAITHFUL | 4 | 0 | **4** |
| MINOR_ERROR | 7 | 0 | 2 |
| FAITHFUL | 19 | 0 | **0** |

Unseen explanations (34 other accepted explanations, production-identical facts): **1 blocked / 34** (an awkward
reading of an internal code « 1 à 200 » — a conservative block, replaced by the deterministic text).

**Limits.** Rules were designed after seeing the 30 calibration cases (overfitting risk mitigated by the 34 unseen
cases, 1 block). Reference labels come from an LLM, not a human. 5 of 7 minor imprecisions still pass (e.g.
« durée minimale » for a total). The checks verify numbers, counts, comparisons, empty results and causal wording —
not every possible reasoning error. Every output remains advisory (`authorizes_execution=false`).

**Decision rule now in place.** The user sees either (a) a model explanation that passed all checks, or (b) a
deterministic explanation copied from the engine facts. An unchecked or refused model text is never shown as the
explanation.
