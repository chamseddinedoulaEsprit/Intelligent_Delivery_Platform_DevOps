# 4.09 — calculated workflow analysis

```powershell
python -m cicd_critical_path analyze --repo owner/name --workflow ci.yml --runs 10 --template-only --out artifacts/runs
```

This command contacts GitHub (GET only). Set GITHUB_TOKEN for private repositories
or higher quota. It does not execute workflows or actions. API responses are
cached under artifacts/cache with hashes; no token/header is persisted.
Rate-limit sleeps are at most 30 seconds and within a 120-second collection
deadline. Longer waits return needs_data and can resume from cached responses.
The cache is refreshed after 300 seconds. Only successful runs with identical
workflow source and complete unambiguous jobs contribute measurements.

Matrix instances are collapsed to their maximum duration within each run, then
medians are computed across runs. Dynamic names/matrices and reusable workflow
jobs are unsupported and return needs_data. Display-name matching must be exact;
missing or skipped jobs exclude that run with a reported reason. No zero fill.
Workflow source is fetched at the latest successful run's head SHA, not HEAD.
Duration medians do not imply that different code revisions are equally fast.

`delivery_agents.operations.critical` and `graph` are imported, not copied.
Seconds are adapted to minutes for their API and back to seconds. Earliest times
are ancestor-subgraph queries to that same routine. Existing bounds: 200 jobs.
What-if scenarios recompute the entire DAG, so another path may become critical.
Parallel split assumes equal independent work and zero overhead. Removing an
edge is explicitly conditional on verifying it is unnecessary. No action executes.
Resource contention, environment approvals, calendars and queue time are excluded.

Without --template-only, AppLLMClient uses the existing application's transport,
profile alias, seed 42, temperature 0, num_ctx 4096, num_predict 320, keep_alive 0.
Missing/unavailable model leads to logged retries and validated template fallback.
No model installation or pull. Validation proves mechanical references only.
