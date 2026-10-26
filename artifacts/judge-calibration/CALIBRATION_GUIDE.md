# Human calibration guide

This sheet contains accepted prototype explanations. Automatic guardrail acceptance is not a semantic label.

Read the explanation and its engine facts in `calibration-facts.json` using the matching `id`.
Do not use the judge output while labelling.

- `FAITHFUL`: every factual claim is supported by the engine facts.
- `MINOR_ERROR`: imprecise wording without a false factual claim, such as “minimum duration” for “total duration”.
- `UNFAITHFUL`: a claim is unsupported by or contradicts the facts.

If uncertain, leave `human_verdict` blank. Enter your own initials in `annotator` for labelled rows.
Do not change `id`, `idea` or `explanation`. Review each case independently.
The judge must not run on this set until human labels exist; measurement requires at least 15 labelled rows.
