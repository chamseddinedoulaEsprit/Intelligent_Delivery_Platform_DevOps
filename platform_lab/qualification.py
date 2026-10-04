"""Persist software checks and explicitly fictional offline model experiments."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from .store import Store,utc
from .models import Registry
from .tools import example,execute
from .ops import save,restore_database
from delivery_agents.operations import FEATURES

def run(out):
    out=Path(out)
    if out.exists():raise FileExistsError('Use a new qualification directory')
    out.mkdir(parents=True)
    cmd=[sys.executable,'-m','unittest','-v','test_regressions','test_audit3','delivery_agents.test_agents',
         'lab.test_lab','lab.test_llm','lab.test_evidence','platform_lab.test_platform','platform_lab.test_safety']
    test=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
    save(out/'tests.json',{'command':cmd,'returncode':test.returncode,'stdout':test.stdout,'stderr':test.stderr,'at':utc()})
    store=Store(out/'models.sqlite');registry=Registry(out/'models',store);models={}
    for aid in FEATURES:
        p=example(aid);save(out/'inputs'/(aid+'.json'),p)
        try:
            model=registry.train(aid,p,allow_fixture=True)
            p.update(model_version=model['version'],decision_at=utc())
            result=execute(aid,p,registry=registry)
            models[aid]={'manifest':model,'inference':result,'scope':'Explicitly fictional training; no production validity'}
        except Exception as exc:models[aid]={'status':'failed','error':str(exc)}
    save(out/'offline-models.json',models)
    store.event('backup-check','qualification',{'fixture':True},{'model_count':len(models)},{'truth_verified':False})
    backup=store.backup(out/'backup.sqlite');restore=restore_database(out/'backup.sqlite',out/'restored.sqlite')
    save(out/'storage-restore.json',{'backup':backup,'restore':restore})
    summary={'tests_returncode':test.returncode,'model_experiments':{aid:r.get('inference',{}).get('computed',{}).get('decision',r.get('status')) for aid,r in models.items()},
       'storage_restore_equal':restore['counts_equal'],'production_models_validated':False}
    save(out/'summary.json',summary);return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();print(json.dumps(run(a.out),indent=2))
