"""Fixed internal helper, never runs repository code or user-supplied commands."""
import sys,json,uuid
from pathlib import Path
if __name__=='__main__':
    if sys.stdin.buffer.readline()!=b'IDP_START\n':raise SystemExit(2)
    here=Path(__file__).resolve();sys.path[:0]=[str(here.parents[1]),str(here.parents[5])]
    from prototype_lab.adapters import fixture,execute,verify,partial
    from prototype_lab.catalog import IDEAS
    try:
        idea,scenario=sys.argv[1:];data=fixture(idea,scenario)
        out=here.parents[1]/'runtime/fixture-audit'/uuid.uuid4().hex;out.mkdir(parents=True)
        result=execute(idea,data,out)
        payload={'inputs':data,'result':result,'verified':verify(idea,data,result),'partial':partial(idea,result),'engine':IDEAS[idea]['engine']}
        raw=json.dumps(payload,ensure_ascii=True,allow_nan=False)
        if len(raw)>60000:raise ValueError('output_limit')
        print(raw)
    except Exception:
        print(json.dumps({'error':'fixture_execution_failed'}));raise SystemExit(1)
