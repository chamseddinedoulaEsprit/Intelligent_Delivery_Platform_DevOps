"""Verify a proposal in a temporary portal copy. Never applies it to the app."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

FOLDER = Path(__file__).resolve().parent
ROOT = FOLDER.parents[1]
SOURCE = ROOT / 'devops_portal'


def hashes():
    files = []
    for folder in ('console', 'portal', 'workflow', 'templates'):
        files += [p for p in (SOURCE / folder).rglob('*') if p.is_file() and p.suffix in ('.py', '.html') and '__pycache__' not in p.parts]
    files += [ROOT / 'platform_lab/api.py', ROOT / 'model_workflow/server.py', ROOT / 'delivery_agents/operations.py']
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def main():
    before = hashes()
    result = None
    with TemporaryDirectory(prefix='idp-phase1b-review-') as temporary:
        copy = Path(temporary) / 'devops_portal'
        copy.mkdir()
        for folder in ('console', 'portal', 'workflow', 'templates'):
            shutil.copytree(SOURCE / folder, copy / folder, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        shutil.copyfile(SOURCE / 'manage.py', copy / 'manage.py')
        for overlay in (FOLDER / 'proposed/devops_portal').rglob('*'):
            if overlay.is_file():
                destination = copy / overlay.relative_to(FOLDER / 'proposed/devops_portal')
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(overlay, destination)
        (copy / 'review_settings.py').write_text('''from workflow.test_settings import *
RUNTIME = BASE_DIR / 'runtime'
RUNTIME.mkdir(exist_ok=True)
DEBUG = False
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
''', encoding='utf-8')
        env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE='1',
                   PORTAL_PRODUCTION='0', PORTAL_SECRET_KEY='public-unit-test-key-not-for-production',
                   IDP_API='http://127.0.0.1:1', IDP_OLLAMA='http://127.0.0.1:1')
        command = [sys.executable, '-B', str(copy / 'manage.py'), 'test', 'workflow', 'console', '--settings=review_settings', '-v', '2']
        result = subprocess.run(command, cwd=copy, env=env, text=True, encoding='utf-8', errors='replace', capture_output=True, timeout=180, shell=False)
        (FOLDER / 'tests-proposition.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        check = subprocess.run([sys.executable, '-B', str(copy / 'manage.py'), 'makemigrations', '--check', '--dry-run', '--settings=review_settings'], cwd=copy, env=env, text=True, encoding='utf-8', capture_output=True, timeout=30, shell=False)
        (FOLDER / 'migration-drift.txt').write_text(check.stdout + check.stderr, encoding='utf-8')
    after = hashes()
    report = {'applied': False, 'application_sources_unchanged': before == after,
              'test_returncode': result.returncode, 'migration_check_returncode': check.returncode,
              'real_backend_requests': False, 'database_used': 'temporary in-memory test database',
              'source_hashes': after}
    (FOLDER / 'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(result.stdout[-1000:] + result.stderr[-11000:])
    print(json.dumps({k: v for k, v in report.items() if k != 'source_hashes'}, indent=2))
    if result.returncode or check.returncode or before != after:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
