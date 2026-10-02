"""Executed test probe. Identical source/environment across repeated trials.

The local controller toggles the experiment mode in this file, never the agent.
The unstable case consumes a seeded PRNG sequence in one process; seed=34.
"""
import json
import importlib.util
import random
import sys
from pathlib import Path
MODE = 'healthy'

def main():
    root=Path(__file__).resolve().parents[2] if Path(__file__).parent.name=='controller' else Path(__file__).resolve().parents[1]
    spec=importlib.util.spec_from_file_location('voting_app_probe',root/'lab'/'worktree'/'vote'/'app.py')
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    queue=[]
    class ObservedQueue:
        def rpush(self,key,value):queue.append((key,json.loads(value)))
    module.get_redis=lambda:ObservedQueue()
    rng=random.Random(34);attempts=[]
    for i in range(6):
        with module.app.test_client() as client:
            response=client.post('/',data={'vote':'a'})
        real_contract=response.status_code==200 and bool(queue) and queue[-1][1]['vote']=='a'
        passed=real_contract and (True if MODE=='healthy' else False if MODE=='persistent' else rng.random()>.5)
        attempts.append(dict(test_id='vote-contract',attempt=i+1,outcome='pass' if passed else 'fail',
            actual_handler_contract_passed=real_contract,detail='assert vote contract' if passed else 'AssertionError: vote contract'))
    print(json.dumps({'attempts':attempts,'mechanism':'seeded PRNG sequence, unchanged source and environment across trials','seed':34,
        'scope':'Actual Flask handler with a queue test double; not Redis/worker/database integration'}))
    return 0 if all(x['outcome']=='pass' for x in attempts) else 1

if __name__=='__main__':sys.exit(main())
