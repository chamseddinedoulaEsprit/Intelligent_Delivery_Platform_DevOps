# Deterministic guardrails v1 vs v2 on the calibration set

Reference labels: CLAUDE (an LLM, see claude_labels.json), N=30. No model call.

| Reference label | N | v1 blocked | v2 blocked |
|---|---:|---:|---:|
| UNFAITHFUL | 4 | 0 | 4 |
| MINOR_ERROR | 7 | 0 | 2 |
| FAITHFUL | 19 | 0 | 0 |

Target: block every UNFAITHFUL, block no FAITHFUL (false positives).

| # | Idea | Label | v1 | v2 |
|---|---|---|---|---|
| 1 | 1.01 | FAITHFUL | pass | pass |
| 2 | 1.02 | FAITHFUL | pass | pass |
| 3 | 1.04 | MINOR_ERROR | pass | BLOCKED causal_overclaim |
| 4 | 1.07 | FAITHFUL | pass | pass |
| 5 | 1.01 | FAITHFUL | pass | pass |
| 6 | 1.02 | FAITHFUL | pass | pass |
| 7 | 1.04 | FAITHFUL | pass | pass |
| 8 | 1.07 | UNFAITHFUL | pass | BLOCKED empty_result_misstated |
| 9 | 2.01 | FAITHFUL | pass | pass |
| 10 | 2.02 | MINOR_ERROR | pass | pass |
| 11 | 2.03 | FAITHFUL | pass | pass |
| 12 | 2.08 | FAITHFUL | pass | pass |
| 13 | 2.01 | FAITHFUL | pass | pass |
| 14 | 2.02 | FAITHFUL | pass | pass |
| 15 | 2.03 | UNFAITHFUL | pass | BLOCKED empty_result_misstated |
| 16 | 2.08 | FAITHFUL | pass | pass |
| 17 | 3.03 | UNFAITHFUL | pass | BLOCKED count_mismatch |
| 18 | 3.04 | FAITHFUL | pass | pass |
| 19 | 3.05 | MINOR_ERROR | pass | BLOCKED causal_overclaim |
| 20 | 3.06 | FAITHFUL | pass | pass |
| 21 | 3.03 | MINOR_ERROR | pass | pass |
| 22 | 3.04 | FAITHFUL | pass | pass |
| 23 | 3.05 | FAITHFUL | pass | pass |
| 24 | 4.02 | FAITHFUL | pass | pass |
| 25 | 4.03 | MINOR_ERROR | pass | pass |
| 26 | 4.04 | FAITHFUL | pass | pass |
| 27 | 4.09 | MINOR_ERROR | pass | pass |
| 28 | 4.02 | FAITHFUL | pass | pass |
| 29 | 4.03 | UNFAITHFUL | pass | BLOCKED comparison_contradiction |
| 30 | 4.04 | MINOR_ERROR | pass | pass |
