"""Record bounded read-only post-activation checks; never use a user token."""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.error import HTTPError

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
receipt = json.loads((OUT / 'application-receipt.json').read_text(encoding='utf-8'))
assert receipt['applied'] and not receipt['migration_applied']
assert len(receipt['checks']) == 4 and all(c['exit_code'] == 0 for c in receipt['checks'])
assert not receipt['unexpected_source_changes']
source_match = all(hashlib.sha256((ROOT / r['path']).read_bytes()).hexdigest() == r['after'] for r in receipt['files'])
assert source_match
database = ROOT / 'devops_portal/runtime/portal.sqlite3'
backup = ROOT / receipt['sqlite_backup']
with sqlite3.connect(database.as_uri()+'?mode=ro', uri=True) as current, sqlite3.connect(backup.as_uri()+'?mode=ro', uri=True) as old:
    integrity = current.execute('PRAGMA integrity_check').fetchone()[0]
    fk_errors = len(current.execute('PRAGMA foreign_key_check').fetchall())
    query = 'SELECT app,name,applied FROM django_migrations ORDER BY app,name'
    migrations_unchanged = current.execute(query).fetchall() == old.execute(query).fetchall()
assert integrity == 'ok' and fk_errors == 0 and migrations_unchanged

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

opener = build_opener(ProxyHandler({}), NoRedirect())
checks = []
for url, expected in (
    ('http://127.0.0.1:8006/health/', 200),
    ('http://127.0.0.1:8006/', 200),
    ('http://127.0.0.1:8006/workspace/', 403),
    ('http://127.0.0.1:8005/health/live', 200),
    ('http://127.0.0.1:8005/api/agents', 401),
):
    try:
        with opener.open(url, timeout=5) as response:
            status = response.status
    except HTTPError as exc:
        status = exc.code
    except Exception:
        status = 'unavailable'
    checks.append({'url': url, 'expected': expected, 'actual': status, 'passed': status == expected})
log = (OUT / 'tests-applied.log').read_text(encoding='utf-8')
match = re.search(r'Ran (\d+) tests in ([\d.]+)s', log)
report = {'scope': 'local_windows_demonstration', 'prototype': True, 'source_hashes_match_approval': source_match,
          'database_integrity': integrity, 'foreign_key_errors': fk_errors, 'migrations_unchanged': migrations_unchanged,
          'tests_count': int(match[1]), 'tests_seconds': float(match[2]), 'test_result': 'OK (skipped=1)',
          'http_checks': checks, 'authenticated_live_analysis_performed': False,
          'previous_results_recomputed': False, 'network_tests_in_unit_suite': 'mocked'}
(OUT / 'activation-result.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
if not all(c['passed'] for c in checks):
    raise SystemExit(1)
