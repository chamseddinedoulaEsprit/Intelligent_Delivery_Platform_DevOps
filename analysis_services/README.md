# Application integration — prepared, not registered

Public functions:

```python
from cicd_critical_path import analyze_critical_path
from change_coverage import analyze_change_coverage
```

Both return status/facts/analysis/validation/evidence_ids, including failures.
`use_llm=False` selects the deterministic template. Inject `github_client` and
`llm_client` for offline tests. Output logs default to artifacts/runs.

Application inspection: model_workflow.server.Handler extends platform_lab's
authenticated HTTP handler; Runtime has a durable Store and one bounded queue.
model_workflow.review_v21.propose uses lab.llm.OllamaClient and profile(aid)'s
alias, not a universal Qwen tag. AppLLMClient reuses that transport and the
existing options. It does not create/change a model or any installed profile.
To compare models later, inject AppLLMClient(..., model=chosen_tag) explicitly;
no model choice or generation campaign is executed here.

JSON extraction retains raw content, accepts one object surrounded by text,
rejects broken objects/multiple objects/duplicates; it never repairs JSON.
Schema and reference validation follows extraction. Existing two validation
attempts and transport retries remain unchanged. LLM requests have a 120-second
per-request timeout, at most six transport calls; this is NOT a global 120-second
analysis deadline. Collection is separately bounded at 120 seconds and Git
subprocesses at 30 seconds each. Queue cancellation is cooperative between
operations, not an interruption of in-flight I/O.

Schemas live under schemas/. Numerical seconds/minutes/rounded percentages are
precalculated in facts before prompting. Mechanical checks cannot ensure units,
semantic attribution or all natural-language function/file mentions. Explicit
IDs, target files, linked references, explicit line/function patterns and
low_confidence caveats are validated. Human review remains mandatory.

The server extension uses the EXISTING queue/worker/store and authentication.
Coverage paths are confined to IDP_ANALYSIS_REPO (default working directory).
No new token file is read by this implementation. Front dashboard.js builds DOM
with textContent (no HTML injection) and reuses existing api() token-in-memory
helper. It displays source badges, facts, recommendations, warnings, loading,
errors and empty state. Jobs are polled through the existing owner-checked API.

See artifacts/explainers-integration-proposed.diff for exact changes proposed
to the existing two files. They have NOT been applied; user validation is
required before registering routes or mounting the UI.
