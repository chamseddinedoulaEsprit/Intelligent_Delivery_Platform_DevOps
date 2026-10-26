"""Review the overlay in a temporary portal; no application migrations or HTTP."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from prepare_review import protected_hashes

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
SOURCE = ROOT / 'devops_portal'


def main():
    reviewed = json.loads((OUT / 'source-hashes.json').read_text(encoding='utf-8'))
    before = protected_hashes()
    if before != reviewed['protected_hashes']:
        raise SystemExit('Application source/DB changed; review baseline before running checks.')
    with TemporaryDirectory(prefix='idp-phase1c-review-') as temp:
        copy = Path(temp) / 'devops_portal'
        copy.mkdir()
        for folder in ('console', 'portal', 'workflow', 'templates'):
            shutil.copytree(SOURCE / folder, copy / folder,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        shutil.copyfile(SOURCE / 'manage.py', copy / 'manage.py')
        for path in (OUT / 'proposed/devops_portal').rglob('*'):
            if path.is_file():
                destination = copy / path.relative_to(OUT / 'proposed/devops_portal')
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, destination)
        (copy / 'review_settings.py').write_text('''from workflow.test_settings import *
RUNTIME = BASE_DIR / 'runtime'
RUNTIME.mkdir(exist_ok=True)
DEBUG = False
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
''', encoding='utf-8')
        env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE='1',
            PYTHONIOENCODING='utf-8', PORTAL_PRODUCTION='0',
            PORTAL_SECRET_KEY='public-review-key-not-for-production',
            IDP_API='http://127.0.0.1:1', IDP_OLLAMA='http://127.0.0.1:1')
        common = [sys.executable, '-B', str(copy / 'manage.py')]
        result = subprocess.run([*common, 'test', 'workflow', 'console', '--settings=review_settings', '-v', '2'],
            cwd=copy, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace',
            timeout=300, shell=False)
        (OUT / 'tests-proposition.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        migration = subprocess.run([*common, 'makemigrations', '--check', '--dry-run', '--settings=review_settings'],
            cwd=copy, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30, shell=False)
        (OUT / 'migration-drift.txt').write_text(migration.stdout + migration.stderr, encoding='utf-8')
    after = protected_hashes()
    report = {'applied': False, 'application_sources_and_db_unchanged': before == after,
        'tests_returncode': result.returncode, 'migration_check_returncode': migration.returncode,
        'real_http_permitted': False, 'database': 'isolated in-memory SQLite',
        'protected_hashes': after}
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(result.stdout[-1200:] + result.stderr[-13000:])
    print(json.dumps({k: v for k, v in report.items() if k != 'protected_hashes'}, indent=2))
    return 0 if result.returncode == migration.returncode == 0 and before == after else 1


if __name__ == '__main__':
    raise SystemExit(main())
