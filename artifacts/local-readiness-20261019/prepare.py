"""Copy only application source for an isolated, unapplied review."""
import hashlib
import json
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
REVIEW = OUT / 'proposed'
excluded = {'.venv', 'runtime', '__pycache__', 'staticfiles'}
before = {}
for source in (ROOT / 'devops_portal').rglob('*'):
    relative = source.relative_to(ROOT)
    if not source.is_file() or any(p in excluded for p in relative.parts):
        continue
    if source.suffix not in ('.py', '.html', '.md', '.txt', '.ps1'):
        continue
    before[relative.as_posix()] = hashlib.sha256(source.read_bytes()).hexdigest()
    target = REVIEW / relative
    if target.exists():
        raise SystemExit('Review already exists; refusing to overwrite it')
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
for name in ('delivery_agents/operations.py', 'platform_lab/api.py', 'model_workflow/server.py'):
    before[name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
(OUT / 'before.json').write_text(json.dumps(before, indent=2), encoding='utf-8')
print('Source copy prepared. No live source or database modified.')
