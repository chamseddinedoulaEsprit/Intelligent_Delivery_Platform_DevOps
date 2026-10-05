"""Observe source/version limitations without manufacturing a change or scan."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path
from platform_lab.laboratory import command
from .runtime import ROOT,save

def check(out,collection):
    out=Path(out)
    if out.exists():raise FileExistsError('New evidence file required')
    root=ROOT/'lab/worktree';git=['git','-c','safe.directory='+str(root),'-C',str(root)]
    head=command(git+['rev-parse','HEAD']);diff=command(git+['diff','--unified=0','HEAD','--','vote/app.py'])
    source=root/'vote/app.py';coverage=json.loads(json.loads((Path(collection)/'handler_tests_and_coverage.json').read_text())['stdout'])
    source_hash=hashlib.sha256(source.read_bytes()).hexdigest() if source.exists() else None
    same=source_hash==coverage['source_sha256'];changed=bool(diff.get('stdout','').strip())
    result={'git_head':head,'diff':diff,'file':'vote/app.py','worktree_source_sha256':source_hash,
      'executed_source_sha256':coverage['source_sha256'],'same_source_bytes':same,'change_observed':changed,
      'coverage_scope':coverage['scope'],'trivy_installed':shutil.which('trivy') is not None,
      'coverage_agent_ready':False,'reason':'No observed changed-line diff for this worktree; source equality alone does not bind coverage to an actual changed commit',
      'source_verified_by_hash':False,'manufactured_diff':False}
    save(out,result);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--collection',required=True);a=p.parse_args()
    r=check(a.out,a.collection);print(json.dumps({k:v for k,v in r.items() if k not in ('git_head','diff')}))
