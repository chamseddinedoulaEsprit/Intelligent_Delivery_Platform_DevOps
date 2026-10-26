"""Prepare only the review overlay, diff and hashes. Never edit application code."""
import difflib
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
STAGED = OUT / 'proposed'
EXISTING = {'devops_portal/portal/urls.py', 'devops_portal/templates/base.html'}


def protected_hashes():
    result = {}
    for folder in ('devops_portal/console', 'devops_portal/portal', 'devops_portal/workflow',
                   'devops_portal/templates', 'delivery_agents', 'platform_lab', 'model_workflow',
                   'analysis_framework', 'analysis_services', 'hybrid_analyzers', 'pipeline_prototypes'):
        for path in (ROOT / folder).rglob('*'):
            if path.is_file() and path.suffix in ('.py', '.html', '.js', '.css') and '__pycache__' not in path.parts:
                result[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    for relative in ('devops_portal/manage.py', 'devops_portal/runtime/portal.sqlite3'):
        path = ROOT / relative
        if path.exists():
            result[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def main():
    baseline = protected_hashes()
    old_receipt = OUT / 'source-hashes.json'
    if old_receipt.exists():
        previous = json.loads(old_receipt.read_text(encoding='utf-8'))
        if previous['protected_hashes'] != baseline:
            raise SystemExit('Application state changed since preparation: review required; no files applied.')
    urls = ROOT / 'devops_portal/portal/urls.py'
    raw = urls.read_bytes()
    assert b'workflow.urls' not in raw
    ending = b'\r\n' if b'\r\n' in raw else b'\n'
    updated = raw.replace(b'from django.urls import path', b'from django.urls import include, path', 1)
    updated = updated.rstrip(b'\r\n') + ending + ending + b"urlpatterns += [path('projects/', include('workflow.urls'))]" + ending
    target = STAGED / urls.relative_to(ROOT)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(updated)
    base = ROOT / 'devops_portal/templates/base.html'
    raw = base.read_bytes()
    marker = b'{% if request.user.is_authenticated %}<span>'
    assert raw.count(marker) == 1
    updated = raw.replace(marker, b'{% if request.user.is_authenticated %}<a href="{% url \'workflow:project_list\' %}">Mes projets</a><span>', 1)
    target = STAGED / base.relative_to(ROOT)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(updated)
    records, changes = {}, []
    for path in sorted(STAGED.rglob('*')):
        if not path.is_file():
            continue
        relative = path.relative_to(STAGED).as_posix()
        old = ROOT / relative
        if old.exists() and relative not in EXISTING:
            raise SystemExit('Unapproved existing path in proposal: ' + relative)
        before = old.read_bytes() if old.exists() else None
        after = path.read_bytes()
        records[relative] = {'before_sha256': hashlib.sha256(before).hexdigest() if before is not None else None,
                             'proposed_sha256': hashlib.sha256(after).hexdigest()}
        changes.extend(difflib.unified_diff(
            before.decode('utf-8').splitlines(keepends=True) if before is not None else [],
            after.decode('utf-8').splitlines(keepends=True),
            fromfile='a/' + relative if before is not None else '/dev/null', tofile='b/' + relative))
    (OUT / 'integration-proposee.diff').write_text(''.join(changes), encoding='utf-8', newline='')
    (OUT / 'source-hashes.json').write_text(json.dumps({'applied': False, 'files': records,
        'protected_hashes': baseline}, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'applied': False, 'existing_files_proposed': sorted(EXISTING),
                      'new_files_proposed': len(records) - len(EXISTING),
                      'protected_files': len(baseline)}, indent=2))


if __name__ == '__main__':
    main()
