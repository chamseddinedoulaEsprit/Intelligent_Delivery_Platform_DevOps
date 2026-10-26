"""Generate the phase 1D overlay/migration/diff on a temporary copy only."""
import difflib
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
APP = ROOT / 'devops_portal'
OVERLAY = OUT / 'proposed'


def protected_hashes():
    paths = []
    for folder in ('devops_portal/console', 'devops_portal/portal', 'devops_portal/workflow',
                   'devops_portal/templates', 'delivery_agents', 'platform_lab', 'model_workflow',
                   'analysis_framework', 'analysis_services', 'hybrid_analyzers', 'pipeline_prototypes'):
        paths.extend(p for p in (ROOT / folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py', '.html', '.js', '.css'))
    paths.append(APP / 'manage.py')
    if (APP / 'runtime/portal.sqlite3').exists():
        paths.append(APP / 'runtime/portal.sqlite3')
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def copy_portal(destination):
    destination.mkdir()
    for folder in ('console', 'portal', 'workflow', 'templates'):
        shutil.copytree(APP / folder, destination / folder, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    shutil.copyfile(APP / 'manage.py', destination / 'manage.py')
    for path in (OVERLAY / 'devops_portal').rglob('*'):
        if path.is_file() and 'migrations' not in path.parts:
            target = destination / path.relative_to(OVERLAY / 'devops_portal')
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    (destination / 'review_settings.py').write_text('''from workflow.test_settings import *
DEBUG = False
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
''', encoding='utf-8')


def environment():
    return dict(os.environ, PYTHONPATH=str(ROOT), PYTHONIOENCODING='utf-8',
        PYTHONDONTWRITEBYTECODE='1', PORTAL_PRODUCTION='0',
        PORTAL_SECRET_KEY='review-only-public-key-not-production',
        IDP_API='http://127.0.0.1:1', IDP_OLLAMA='http://127.0.0.1:1')


def main():
    before = protected_hashes()
    old = OUT / 'source-hashes.json'
    if old.exists() and json.loads(old.read_text(encoding='utf-8'))['protected_hashes'] != before:
        raise SystemExit('Application changed since review baseline; no application performed.')
    raw = (APP / 'workflow/models.py').read_bytes()
    assert b'pipeline_models' not in raw
    ending = b'\r\n' if b'\r\n' in raw else b'\n'
    target = OVERLAY / 'devops_portal/workflow/models.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw.rstrip(b'\r\n') + ending + ending +
        b'# Phase 1D models live separately; existing domain models remain unchanged.' + ending +
        b'from .pipeline_models import PipelineRun, JobRun, JobDependency' + ending)
    with TemporaryDirectory(prefix='idp-phase1d-migration-review-') as temp:
        copy = Path(temp) / 'devops_portal'
        copy_portal(copy)
        command = [sys.executable, '-B', str(copy / 'manage.py'), 'makemigrations', 'workflow',
                   '--name', 'pipeline_runs', '--settings=review_settings', '--noinput']
        result = subprocess.run(command, cwd=copy, env=environment(), capture_output=True,
            text=True, encoding='utf-8', errors='replace', timeout=60, shell=False)
        (OUT / 'migration-generation.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        if result.returncode:
            print((result.stdout + result.stderr)[-8000:])
            raise SystemExit(result.returncode)
        migration = copy / 'workflow/migrations/0002_pipeline_runs.py'
        contents = migration.read_text(encoding='utf-8').splitlines(keepends=True)
        if contents and contents[0].startswith('# Generated'):
            contents[0] = '# Phase 1D review migration; generated on a temporary copy, not applied.\n'
        target = OVERLAY / 'devops_portal/workflow/migrations/0002_pipeline_runs.py'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(''.join(contents), encoding='utf-8')
    records, changes = {}, []
    for path in sorted(OVERLAY.rglob('*')):
        if not path.is_file():
            continue
        name = path.relative_to(OVERLAY).as_posix()
        actual = ROOT / name
        assert name == 'devops_portal/workflow/models.py' or not actual.exists(), 'Unapproved existing file: ' + name
        previous = actual.read_bytes() if actual.exists() else None
        proposed = path.read_bytes()
        records[name] = {'before_sha256': hashlib.sha256(previous).hexdigest() if previous is not None else None,
                         'proposed_sha256': hashlib.sha256(proposed).hexdigest()}
        changes.extend(difflib.unified_diff(previous.decode('utf-8').splitlines(keepends=True) if previous is not None else [],
            proposed.decode('utf-8').splitlines(keepends=True), fromfile='a/' + name if previous is not None else '/dev/null', tofile='b/' + name))
    assert before == protected_hashes()
    (OUT / 'source-hashes.json').write_text(json.dumps({'applied': False, 'files': records,
        'protected_hashes': before}, indent=2) + '\n', encoding='utf-8')
    (OUT / 'integration-proposee.diff').write_text(''.join(changes), encoding='utf-8', newline='')
    print(json.dumps({'applied': False, 'existing_files_proposed': ['devops_portal/workflow/models.py'],
        'new_files_proposed': len(records)-1, 'migration_proposed': 'workflow 0002_pipeline_runs',
        'application_files_and_db_unchanged': True}, indent=2))


if __name__ == '__main__':
    main()
