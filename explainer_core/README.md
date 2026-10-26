# Shared explainer — step 2 only

Facts are supplied by deterministic code. This package performs no DAG or
coverage calculation and does not modify existing APIs or profiles.

Install dependencies yourself from the repository root (nothing was installed
by this implementation):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-explainers.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests_explainers -v
```

On Ubuntu, use `.venv/bin/python` instead. Tests use fixed fake responses and
mock HTTP responses only, never a real provider. No pytest dependency.

`LLMClient.complete(system, user, schema)` returns a dictionary and retains the
original content in `last_raw`. Ollama uses `/api/chat`, `format=schema`,
`stream=false`, temperature 0, and a configurable per-request timeout.
See https://docs.ollama.com/api/chat. Only Ollama is implemented; unsupported
providers fail explicitly. No model download, activation, or pull is performed.
The example environment file documents variables; it is not loaded implicitly.

Call `explain(facts, schema, client, fallback, validators=..., out=...)`.
The domain module provides its own strict schema, reference validators and
deterministic `fallback(facts)`; the core does not invent domain facts.
There are two validation attempts, with up to two transport retries per attempt
(at most six HTTP requests). The prompt is identical across attempts; invalid
outputs are never repaired. `validation.attempts` counts actual client calls,
including transport failures; logs also retain the validation attempt number.
JSON parsing rejects fences, duplicate keys, non-finite literals and non-objects.
Truncation reported by the provider causes rejection even for parsable JSON.
Missing jsonschema fails closed before any call. Fallback is validated too;
an invalid template raises rather than returning an unchecked answer.

`use_llm=False` implements the template-only baseline without calls. Domain
modules will use it for covered/needs_data. Every final result has facts,
analysis, validation (schema_ok, references_ok, attempts, source) and evidence_ids.
Sources are llm_validated or template_fallback; facts remain unmodified.

Every call is recorded in a unique directory beneath artifacts/runs by default.
Records contain configured provider/model, input, original content, generation
metadata when available, validation and a SHA256 over canonical JSON excluding
the sha256 field. Files are created exclusively, never overwritten.
Known credential fields and the configured API key are redacted before logging;
the SHA256 covers the persisted redacted record, not secret-bearing originals.
Do not supply secrets in facts: this redaction is not a universal secret detector.
Transport exception text and HTTP headers are never written. Fake runs explicitly
identify provider=fake; fake stop reasons are not measured generation results.
Client instances hold last-response state and must not be shared concurrently.

Numeric validation checks decimal/scientific numbers in explanatory strings
against actual numeric fact values, with absolute rounding tolerance 0.005.
Identifier fields are excluded and must be checked by domain reference validators.
This does not prove semantic support, units, attribution, numbers written as words,
or the correctness of a quoted calculation. Priority fields must be constrained
by the domain schema. Human semantic review remains necessary. Domain modules
must materialize all quotable percentages/counts into numerical facts first.

## Planned later steps — not implemented or executed

- Reuse delivery_agents.operations.critical by import with an explicit seconds
  to minutes adapter; do not copy its DAG algorithm. Scenario DAGs use that import.
- Reuse compute('3.06', ...) after coverage formats identify executable lines;
  an adapter must distinguish absent/non-executable lines from uncovered lines.
- Add cross-module non-regression tests on the same inputs when these modules
  exist in steps 3/4. They cannot compare nonexistent new modules in step 2.
- Evaluate at least two user-selected LLM_MODEL values on identical frozen facts
  and schemas, separately from the template-only baseline. Model choices remain
  unset; no evaluation or generation campaign has been launched.
- Defects4J demonstration postponed; no Perl/Java/tool installation attempted.
- No endpoint registration or edit to an existing file without review of its diff.
