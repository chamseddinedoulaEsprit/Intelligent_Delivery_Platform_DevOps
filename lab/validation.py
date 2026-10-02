"""Record the actual interpreter, regression checks and Compose validation."""
import json
import sys
from .common import RESULTS, command, compose, save


def main():
    tests=command([sys.executable,'-m','unittest','test_regressions','test_audit3','lab.test_lab','lab.test_llm','-v'],timeout=120)
    config=compose('config','--quiet',timeout=30)
    save(RESULTS/'regression-tests.json',tests)
    save(RESULTS/'compose-validation.json',config)
    print(json.dumps(dict(python=sys.executable,regressions=tests['status'],compose=config['status'])))
    return 0 if tests['returncode']==0 and config['returncode']==0 else 1


if __name__=='__main__':sys.exit(main())
