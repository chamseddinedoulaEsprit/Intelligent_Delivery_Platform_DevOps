"""Create a SHA256 manifest for the review package, excluding the local demo DB."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKIP_PREFIXES = (
    "demo/.git/",
    "demo/devops_portal/runtime/",
    "demo/runtime/",
    "demo/browser-profile/",
)
items = []
for path in sorted(ROOT.rglob("*")):
    if not path.is_file() or path.name == "manifest-sha256.json":
        continue
    rel = path.relative_to(ROOT).as_posix()
    if rel.startswith(SKIP_PREFIXES):
        continue
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    items.append({"path": rel, "sha256": digest, "bytes": path.stat().st_size})
(ROOT / "manifest-sha256.json").write_text(
    json.dumps({"scope": "isolated review package; demo SQLite, runtime secrets and internal .git metadata excluded", "files": items}, indent=2) + "\n",
    encoding="utf-8",
)
print(f"manifest entries: {len(items)}")
