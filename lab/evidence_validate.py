"""Record real Linux software tests and Docker Compose validation separately from inference."""
import json
import sys
from .common import RESULTS, command, compose, save


def main():
    tests=command([sys.executable,'-m','unittest','test_regressions','test_audit3','lab.test_lab','lab.test_llm','lab.test_evidence','-v'],timeout=120)
    config=compose('config','--quiet',timeout=30)
    save(RESULTS/'software-validation.json',dict(interpreter=sys.executable,platform=sys.platform,tests=tests,compose=config,
        new_enforcement_tests='simulated_client',real_model_tests='development/diagnostics and sealed/diagnostics'))
    print(json.dumps(dict(python=sys.executable,tests=tests['status'],compose=config['status'],stdout=tests['stdout'],stderr=tests['stderr'])))
    return 0 if tests['returncode']==0 and config['returncode']==0 else 1


if __name__=='__main__':sys.exit(main())
