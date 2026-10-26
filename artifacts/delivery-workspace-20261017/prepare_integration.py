"""Create the review diff; never edit existing application files or migrate SQLite."""
from pathlib import Path
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
baseline = json.loads((OUT/'before.json').read_text(encoding='utf-8'))
changes = {
    'devops_portal/portal/settings.py': lambda text: text + "\n# Evidence-driven workflow workspace; existing analyzers remain behind 8005.\nINSTALLED_APPS = [*INSTALLED_APPS, 'delivery.apps.DeliveryConfig']\n",
    'devops_portal/portal/urls.py': lambda text: text + "\nurlpatterns += [path('workspace/', include('delivery.urls'))]\n",
    'devops_portal/templates/base.html': lambda text: text.replace("<a href=\"{% url 'workflow:project_list' %}\">", "<a href=\"{% url 'delivery:dashboard' %}\">Espace DevOps</a><a href=\"{% url 'workflow:project_list' %}\">", 1),
}
full, existing, entries = [], [], {}
for name, transform in changes.items():
    source = ROOT/name
    before = source.read_bytes()
    if hashlib.sha256(before).hexdigest() != baseline[name]:
        raise SystemExit('Existing file changed; review required: ' + name)
    text = before.decode('utf-8')
    after = transform(text).encode('utf-8')
    target = OUT/'proposed'/name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(after)
    diff = list(difflib.unified_diff(text.splitlines(keepends=True), after.decode('utf-8').splitlines(keepends=True), fromfile='a/'+name, tofile='b/'+name))
    full.extend(diff); existing.extend(diff)
    entries[name] = {'before': hashlib.sha256(before).hexdigest(), 'after': hashlib.sha256(after).hexdigest()}
for source in sorted((ROOT/'devops_portal/delivery').rglob('*')):
    if not source.is_file() or '__pycache__' in source.parts or source.suffix not in ('.py', '.html', '.md', '.json'):
        continue
    name = source.relative_to(ROOT).as_posix()
    body = source.read_bytes()
    full.extend(difflib.unified_diff([], body.decode('utf-8').splitlines(keepends=True), fromfile='/dev/null', tofile='b/'+name))
    entries[name] = {'before': None, 'after': hashlib.sha256(body).hexdigest()}
(OUT/'integration-proposee.diff').write_text(''.join(full), encoding='utf-8')
(OUT/'existing-files.diff').write_text(''.join(existing), encoding='utf-8')
(OUT/'integration-manifest.json').write_text(json.dumps({'activated': False, 'application_migrations_applied': False,
    'existing_files': list(changes), 'files': entries}, indent=2), encoding='utf-8')
print('Existing files:', len(changes), 'New files:', len(entries)-len(changes), 'Diff lines:', len(''.join(full).splitlines()))
