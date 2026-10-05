"""Read-only HTTP and simulated DOM checks; never export authentication tokens."""
import argparse
import json
import subprocess
from pathlib import Path
import requests
from .runtime import ROOT,save

def check(out):
    client=requests.Session();client.trust_env=False
    base='http://127.0.0.1:8005'
    accounts=json.loads((ROOT/'lab/results/hardened-service/auth.json').read_text())['accounts']
    token=next(a['token'] for a in accounts if a['role']=='operator')
    denied=client.get(base+'/api/agents',timeout=10)
    headers={'Authorization':'Bearer '+token}
    html=client.get(base+'/',timeout=10);html.raise_for_status()
    response=client.get(base+'/api/agents',headers=headers,timeout=10);response.raise_for_status();rows=response.json()
    assert len(rows)==31 and len({r['alias'] for r in rows})==31
    assert all('legacy_profile' in r for r in rows)
    assert denied.status_code==401
    source='const IDP_TEST_HTML='+json.dumps(html.text)+';const IDP_TEST_ROWS='+json.dumps(rows)+';\n'
    source+=(ROOT/'model_workflow/dashboard_smoke.cjs').read_text(encoding='utf-8')
    executed=subprocess.run(['node'],input=source,text=True,capture_output=True,timeout=30)
    if executed.returncode:raise RuntimeError(executed.stderr)
    result={'html_status':html.status_code,'unauthenticated_catalog_status':denied.status_code,
            'catalog_count':len(rows),'aliases_unique':True,'legacy_profiles_available':True,
            'dom':json.loads(executed.stdout),'tokens_recorded':False,'actual_model_calls':0}
    save(Path(out),result);return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True)
    args=parser.parse_args();print(json.dumps(check(args.out)))
