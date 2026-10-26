# 3.06 — changed executable line coverage

```powershell
python -m change_coverage analyze --base main --head HEAD --coverage coverage.xml --repo . --template-only --out artifacts/runs
```

Read-only Git commands pin base/head to SHAs, inspect committed HEAD sources,
and parse added/modified head-side lines from diff -U0. No checkout or mutation
of the analyzed repository. Tests, generated and configuration files are
excluded using configurable fnmatch patterns; source extensions are allowlisted.
Deleted-only lines have no HEAD execution coverage and are outside this measure.

Adapters: coverage.py JSON, coverage.py/Cobertura XML, JaCoCo XML, LCOV (.info or
.lcov). Non-executable lines absent from both covered/uncovered are not gaps.
Missing/ambiguous file matches produce needs_data, never zero coverage. JaCoCo
uses instruction line hits (ci > 0), not branch coverage. Namespace-prefixed XML
is not implemented. A commit_sha in JSON meta is verified; other reports carry
coverage_revision_verified=false because their revision cannot be proven.

The gap decision imports delivery_agents.operations.compute('3.06', ...).
Sources are required for uncovered blocks. Python function boundaries use AST;
other languages use explicitly unverified regex hints. Excerpts have a 3000
character budget and a visible EXCERPT_TRUNCATED marker. Existing tests are
filename substring suggestions, not proved imports or test effectiveness.
No changed executable lines gives covered with percentage null (empty denominator).
covered/needs_data bypass the LLM. Gaps invoke AppLLMClient with strict validation
and template fallback. Missing report returns needs_data; no coverage is invented.

Defects4J demonstration remains deferred. No training, Kaggle notebook or tool
installation is involved. Coverage is not evidence that assertions are adequate.
