"""Exact phase 1D application. No migrations, backend calls or installs here."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
MODIFIED = 'devops_portal/workflow/models.py'
NEW = {
    'devops_portal/workflow/pipeline_models.py',
    'devops_portal/workflow/migrations/0002_pipeline_runs.py',
    'devops_portal/workflow/tests/test_pipelines.py',
    *('devops_portal/workflow/services/' + name for name in (
        'pipeline_commands.py', 'pipeline_manifest.py', 'pipeline_process.py',
        'pipeline_worker.py', 'pipelines.py')),
}
DATABASE = 'devops_portal/runtime/portal.sqlite3'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    receipt = OUT / 'application-receipt.json'
    if receipt.exists():
        raise SystemExit('Application receipt exists: do not reapply.')
    review = json.loads((OUT / 'source-hashes.json').read_text(encoding='utf-8'))
    manifest = json.loads((OUT / 'manifest.json').read_text(encoding='utf-8'))
    assert set(review['files']) == {MODIFIED, *NEW}
    for relative, expected in manifest['files'].items():
        assert sha(OUT / relative) == expected, 'Changed review artifact: ' + relative
    for relative, expected in review['protected_hashes'].items():
        if relative != DATABASE:
            assert sha(ROOT / relative) == expected, 'Source drift: ' + relative
    actual_overlay = {p.relative_to(OUT / 'proposed').as_posix()
        for p in (OUT / 'proposed').rglob('*') if p.is_file()}
    assert actual_overlay == set(review['files'])
    contents, diff = {}, []
    for relative, record in review['files'].items():
        target, proposed = ROOT / relative, OUT / 'proposed' / relative
        assert target.resolve().is_relative_to(ROOT.resolve())
        assert sha(proposed) == record['proposed_sha256']
        before = target.read_bytes() if target.exists() else None
        if relative == MODIFIED:
            assert before is not None and sha(target) == record['before_sha256']
        else:
            assert before is None and record['before_sha256'] is None
        after = proposed.read_bytes()
        contents[relative] = (before, after)
        diff.extend(difflib.unified_diff(
            before.decode('utf-8').splitlines(keepends=True) if before is not None else [],
            after.decode('utf-8').splitlines(keepends=True),
            fromfile='a/' + relative if before is not None else '/dev/null', tofile='b/' + relative))
    assert ''.join(diff) == (OUT / 'integration-proposee.diff').read_bytes().decode('utf-8')
    before, after = contents[MODIFIED]
    ending = b'\r\n' if b'\r\n' in before else b'\n'
    assert after == before.rstrip(b'\r\n') + ending + ending + \
        b'# Phase 1D models live separately; existing domain models remain unchanged.' + ending + \
        b'from .pipeline_models import PipelineRun, JobRun, JobDependency' + ending
    print(json.dumps({'preflight': 'passed', 'exact_diff_match': True,
        'modified_existing': [MODIFIED], 'new_files': len(NEW), 'applying': args.apply}, indent=2))
    if not args.apply:
        return
    backup = OUT / 'application-originals' / MODIFIED
    backup.parent.mkdir(parents=True, exist_ok=True)
    backup.write_bytes(contents[MODIFIED][0])
    for relative, (_, raw) in contents.items():
        target = ROOT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    protected = {n:h for n,h in review['protected_hashes'].items() if n not in (MODIFIED, DATABASE)}
    applied = {n:sha(ROOT / n) for n in contents}
    assert all(applied[n] == review['files'][n]['proposed_sha256'] for n in applied)
    assert all(sha(ROOT / n) == h for n,h in protected.items())
    receipt.write_text(json.dumps({'applied': True, 'exact_diff_match': True,
        'files': applied, 'protected_hashes': protected,
        'database_before_migration_sha256': sha(ROOT / DATABASE),
        'migration_applied_by_this_script': False, 'phase_1E_started': False}, indent=2) + '\n', encoding='utf-8')
    print('Approved phase 1D sources applied. Migration not yet applied.')


if __name__ == '__main__':
    main()
