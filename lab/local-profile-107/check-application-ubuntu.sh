#!/bin/sh
set -eu
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
.venv-wsl/bin/python - <<'PY'
import json
from datetime import datetime, timezone
from pathlib import Path
from model_workflow.profile_107 import TAG
from model_workflow.review_v21 import profile, propose

metadata = profile('1.07')
assert metadata['alias'] == TAG and metadata['weights_fine_tuned'] is True
payload = {'query_text': 'Le job ne trouve pas le fichier settings-local.ini.',
           'decision_at': '2026-10-12T00:00:00Z',
           'documents': [{'id': 'manual-application-smoke',
                          'text': 'Un job précédent ne trouvait pas settings-local.ini.',
                          'available_at': '2026-01-01T00:00:00Z'}]}
result = propose('1.07', payload, {'computed': {'decision': 'retrieved'}},
                 {'kind': 'manual_integration_smoke'}, timeout=180)
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
dest = Path('lab/local-profile-107') / ('application-smoke-' + stamp + '.json')
dest.write_text(json.dumps(result, ensure_ascii=False, indent=2))
print(json.dumps({key: result.get(key) for key in
                 ('profile', 'status', 'model_called', 'execution_kind', 'generated_tokens',
                  'stop_reason', 'rejected_by_guard', 'model_abstained', 'error')}))
assert result['model_called'] and result['profile'] == TAG
assert result.get('rejected_by_guard') is not True
PY
