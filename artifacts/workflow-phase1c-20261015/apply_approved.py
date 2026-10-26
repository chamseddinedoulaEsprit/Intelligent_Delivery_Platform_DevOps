"""Apply exactly the approved phase 1C overlay after hashes and diff checks.

Default: read-only preflight. Pass --apply only after explicit user approval.
No database migration, settings change, installation or backend call.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
MODIFIED = {'devops_portal/portal/urls.py', 'devops_portal/templates/base.html'}
NEW = {
    'devops_portal/workflow/forms.py', 'devops_portal/workflow/views.py',
    'devops_portal/workflow/urls.py', 'devops_portal/workflow/services/portal.py',
    'devops_portal/workflow/tests/test_portal.py',
    *('devops_portal/workflow/templates/workflow/' + name for name in (
        'pagination.html', 'project_list.html', 'project_form.html',
        'project_detail.html', 'repository_form.html', 'repository_detail.html')),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    options = parser.parse_args()
    receipt_path = OUT / 'application-receipt.json'
    if receipt_path.exists():
        raise SystemExit('Application receipt already exists; do not reapply or overwrite current code.')
    review = json.loads((OUT / 'source-hashes.json').read_text(encoding='utf-8'))
    manifest = json.loads((OUT / 'manifest.json').read_text(encoding='utf-8'))
    assert set(review['files']) == MODIFIED | NEW, 'Unexpected proposal paths'
    for name, expected in manifest['files'].items():
        assert sha(OUT / name) == expected, 'Review artifact changed: ' + name
    for name, expected in review['protected_hashes'].items():
        assert sha(ROOT / name) == expected, 'Protected source/runtime drift: ' + name
    staged_paths = {p.relative_to(OUT / 'proposed').as_posix()
                    for p in (OUT / 'proposed').rglob('*') if p.is_file()}
    assert staged_paths == set(review['files']), 'Unexpected overlay contents'
    diff, contents = [], {}
    for name, record in review['files'].items():
        destination, staged = ROOT / name, OUT / 'proposed' / name
        assert destination.resolve().is_relative_to(ROOT.resolve())
        assert sha(staged) == record['proposed_sha256'], 'Changed proposal: ' + name
        if name in MODIFIED:
            assert destination.is_file() and sha(destination) == record['before_sha256']
            before = destination.read_bytes()
        else:
            assert not destination.exists() and record['before_sha256'] is None
            before = None
        after = staged.read_bytes()
        contents[name] = (before, after)
        diff.extend(difflib.unified_diff(
            before.decode('utf-8').splitlines(keepends=True) if before is not None else [],
            after.decode('utf-8').splitlines(keepends=True),
            fromfile='a/' + name if before is not None else '/dev/null', tofile='b/' + name))
    assert ''.join(diff) == (OUT / 'integration-proposee.diff').read_bytes().decode('utf-8'), 'Diff changed'
    # Also inspect that the two modifications contain precisely the reviewed additions.
    old, proposed = contents['devops_portal/portal/urls.py']
    ending = b'\r\n' if b'\r\n' in old else b'\n'
    exact = old.replace(b'from django.urls import path', b'from django.urls import include, path', 1)
    exact = exact.rstrip(b'\r\n') + ending + ending + b"urlpatterns += [path('projects/', include('workflow.urls'))]" + ending
    assert proposed == exact
    old, proposed = contents['devops_portal/templates/base.html']
    marker = b'{% if request.user.is_authenticated %}<span>'
    assert old.count(marker) == 1
    assert proposed == old.replace(marker,
        b'{% if request.user.is_authenticated %}<a href="{% url \'workflow:project_list\' %}">Mes projets</a><span>', 1)
    print(json.dumps({'preflight': 'passed', 'modified_existing': sorted(MODIFIED),
                      'new_files': len(NEW), 'protected_files_checked': len(review['protected_hashes']),
                      'exact_diff_match': True, 'applying': options.apply}, indent=2))
    if not options.apply:
        return
    # All checks precede every application write. Back up only the two source files.
    for name in sorted(MODIFIED):
        backup = OUT / 'application-originals' / name
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_bytes(contents[name][0])
    for name, (_, after) in contents.items():
        destination = ROOT / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(after)
    applied = {name: sha(ROOT / name) for name in contents}
    assert all(applied[n] == review['files'][n]['proposed_sha256'] for n in applied)
    protected = {n: digest for n, digest in review['protected_hashes'].items() if n not in MODIFIED}
    assert all(sha(ROOT / n) == digest for n, digest in protected.items())
    receipt = {'applied': True, 'exact_diff_match': True, 'modified_existing': sorted(MODIFIED),
        'new_files': sorted(NEW), 'files': applied, 'protected_hashes': protected,
        'migrations_applied': False, 'phase_1D_started': False}
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print('Approved phase 1C applied; all source hashes match. No migration applied.')


if __name__ == '__main__':
    main()
