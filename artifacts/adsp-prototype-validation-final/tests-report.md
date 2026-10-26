# Tests and verified execution

The final isolated regression is recorded in `evidence/full-results.json`:

- 356 tests executed; 355 passed; 1 skipped; 0 failures and 0 errors.
- The skipped test is the existing Windows symlink privilege case.
- Django system check: no issues.
- `makemigrations --check --dry-run`: `No changes detected`.
- The targeted laboratory run covers ownership, CSRF, permission checks,
  idempotence, fixed helper timeouts, evidence hashes, profile metadata and all
  16 IDs.

The fixture exercise ran two cases per idea. Primary outcomes are 12 completed
and 4 partial (2.01, 2.08, 3.03, 4.02); all 16 missing-data cases are
`WAITING_DATA`. These are execution states, not quality scores.

`evidence/llm-probe.json` is the preserved historical single-model probe. The
current Models page probes the four BO-specific Ubuntu Ollama targets and writes
the current result to the isolated runtime status file. Neither probe establishes
domain accuracy or fine-tuning quality.
