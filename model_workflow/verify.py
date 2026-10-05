"""Actual bounded local integration checks, archived independently of model quality."""
import argparse
import hashlib
import json
from pathlib import Path
from lab.application_checks import journey
from lab.llm import OllamaClient
from .profiles import profile
from .runtime import save,ROOT,ORDER
from platform_lab.store import utc

def verify(out):
    out=Path(out)
    if out.exists():raise FileExistsError('Use a new verification directory; previous evidence is preserved')
    out.mkdir(parents=True)
    evidence=journey(trace_queue=True);save(out/'post-probe-journey.json',evidence)
    client=OllamaClient();tags=client.request('/api/tags',timeout=10)
    installed={m['name']:m for m in tags['models']};profiles=[]
    for aid in ORDER:
        p=profile(aid);m=installed.get(p['alias']);valid=False
        if m:
            show=client.request('/api/show',{'model':p['alias']},timeout=10)
            valid=show.get('system')==p['system']
        profiles.append({'idea':aid,'alias':p['alias'],'installed':m is not None,'system_verified':valid,
            'digest':(m or {}).get('digest'),'profile_sha256':p['profile_sha256']})
    sealed=json.loads((ROOT/'lab/results/hardened-20261003/final-31/manifest.json').read_text())
    previous=[{'path':path,'unchanged':hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==sha}
        for path,sha in sealed['code_sha256'].items()]
    result={'checked_at':utc(),'journey':evidence,'profiles':profiles,'previous_sealed_code':previous,
        'fine_tuning_performed':False,'semantic_model_quality_verified':False,
        'scope':'Executed local Docker journey, installed system prompts and file preservation; no production validation'}
    save(out/'integration.json',result)
    return {'profiles_installed':sum(p['installed'] for p in profiles),'systems_verified':sum(p['system_verified'] for p in profiles),
        'previous_files_unchanged':sum(p['unchanged'] for p in previous),'journey':evidence.get('status')}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);args=parser.parse_args();print(json.dumps(verify(args.out)))
