# Judge calibration

> **Reference labels: CLAUDE (an LLM), not a human.** At the user's request, the 30 reference labels were written by Claude, each with a written reason (`claude_labels.json`). The script's wording "Human-labelled" below therefore means "reference-labelled": this table measures agreement between the Qwen judge and a different LLM reference, not human calibration.

Human-labelled N=30; judged N=30; NOT_JUDGED N=0.
Raw agreement: 0.6000 (judged N=30).
Cohen kappa: 0.0400 (judged N=30).
NOT_JUDGED rate: 0.0000 (labelled N=30).
Human UNFAITHFUL judged FAITHFUL: 3 (labelled N=30).

| Human \ Judge | FAITHFUL | MINOR_ERROR | UNFAITHFUL |
|---|---:|---:|---:|
| FAITHFUL | 17 | 0 | 2 |
| MINOR_ERROR | 7 | 0 | 0 |
| UNFAITHFUL | 3 | 0 | 1 |

Predeclared rule: usable only if kappa >= 0.6 and no human UNFAITHFUL explanation is judged FAITHFUL.
Decision: judge_unreliable.
