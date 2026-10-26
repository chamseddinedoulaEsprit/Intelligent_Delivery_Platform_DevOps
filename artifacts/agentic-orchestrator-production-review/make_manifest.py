"""Hash the review deliverables; exclude copied runtime state and Git metadata."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
entries = []
for path in sorted(root.rglob('*')):
    if not path.is_file():
        continue
    rel = path.relative_to(root)
    if path.name == 'manifest-sha256.json' or any(part in ('.git', 'runtime', '__pycache__') for part in rel.parts):
        continue
    data = path.read_bytes()
    entries.append({'path': rel.as_posix(), 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)})
(root / 'manifest-sha256.json').write_text(
    json.dumps({'scope': 'isolated review; runtime database, keys and Git metadata excluded',
                'files': entries}, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
print(f'Hashed {len(entries)} files')
