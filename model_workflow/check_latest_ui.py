"""Offline presentation smoke check with archived profiles and inputs; no tokens."""
import json
import subprocess
from pathlib import Path

root=Path(__file__).resolve().parents[1]
profiles=json.loads((root/'model_workflow/profiles-v2/manifest.json').read_text(encoding='utf-8'))['profiles']
inputs=json.loads((root/'lab/results/personalized-workflow-20261004/run01/inputs.json').read_text(encoding='utf-8'))
rows=[]
for profile in profiles:
    sample={**inputs[profile['id']],'_fixture':False}
    rows.append({**profile,'example':sample,'fixture_example':{**sample,'_fixture':True},'provenance':{'kind':'smoke_test_fixture'}})
source='const IDP_TEST_HTML='+json.dumps((root/'model_workflow/dashboard.html').read_text(encoding='utf-8'))+';const IDP_TEST_ROWS='+json.dumps(rows)+';\n'
source+=(root/'model_workflow/dashboard_smoke.cjs').read_text(encoding='utf-8')
r=subprocess.run(['node'],input=source,text=True,encoding='utf-8',capture_output=True,timeout=30)
if r.returncode:raise RuntimeError(r.stderr)
print(r.stdout)
