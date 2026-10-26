"""Tests + proposed migration on isolated in-memory SQLite, never the portal DB."""
import json
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from prepare_review import OUT, ROOT, OVERLAY, protected_hashes, copy_portal, environment


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--focused', action='store_true')
    options = parser.parse_args()
    before = protected_hashes()
    expected = json.loads((OUT / 'source-hashes.json').read_text(encoding='utf-8'))
    assert before == expected['protected_hashes']
    with TemporaryDirectory(prefix='idp-phase1d-test-review-') as temp:
        copy = Path(temp) / 'devops_portal'
        copy_portal(copy)
        shutil.copyfile(OVERLAY / 'devops_portal/workflow/migrations/0002_pipeline_runs.py',
                        copy / 'workflow/migrations/0002_pipeline_runs.py')
        commands = [
            ('tests-focused' if options.focused else 'tests-proposition',
             ['test', *(['workflow.tests.test_pipelines'] if options.focused else ['workflow', 'console']), '--settings=review_settings', '-v', '2']),
            ('migration-drift', ['makemigrations', '--check', '--dry-run', '--settings=review_settings']),
        ]
        results = []
        for label, args in commands:
            path = OUT / (label + '.log')
            try:
                with path.open('w', encoding='utf-8') as log:
                    result = subprocess.run([sys.executable, '-B', str(copy / 'manage.py'), *args],
                        cwd=copy, env=environment(), stdout=log, stderr=subprocess.STDOUT,
                        timeout=300, shell=False)
                code = result.returncode
            except subprocess.TimeoutExpired:
                code = 124
                with path.open('a', encoding='utf-8') as log:
                    log.write('\nREVIEW_PROCESS_TIMEOUT: results incomplete.\n')
            output = path.read_text(encoding='utf-8', errors='replace')
            results.append({'step': label, 'returncode': code})
            print(output[-14000:], flush=True)
    after = protected_hashes()
    report = {'applied': False, 'results': results, 'application_files_and_db_unchanged': before == after,
        'database': 'isolated in-memory SQLite', 'migration_applied_to_application': False,
        'no_8005_or_analyzer_calls': True, 'phase_1E_started': False, 'protected_hashes': after}
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k != 'protected_hashes'}, indent=2))
    return 0 if before == after and all(r['returncode'] == 0 for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
