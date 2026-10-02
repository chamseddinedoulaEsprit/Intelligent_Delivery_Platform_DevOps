"""Read installed models and execute a harmless native-tool round trip. Never pull."""
import argparse
import json
import sys
import time
import uuid
import requests
from pathlib import Path
from .common import LAB, RESULTS, command, save, utc


def inspect(base_url='http://127.0.0.1:11434', output=None):
    output=Path(output or RESULTS/'ollama-inspection.json')
    session=requests.Session();session.trust_env=False
    def api(path,payload=None,timeout=180):
        r=session.get(base_url+path,timeout=timeout) if payload is None else session.post(base_url+path,json=payload,timeout=timeout)
        r.raise_for_status();return r.json()
    report=dict(collected_at=utc(),base_url=base_url,python=sys.executable,
        cli_list=command(['ollama','list'],20),cli_version=command(['ollama','--version'],10),
        gpu=command(['nvidia-smi'],15),memory=command(['free','-b'],10),models=[])
    try:
        report['version']=api('/api/version',timeout=5);report['tags']=api('/api/tags',timeout=5)
    except Exception as e:
        report['status']='blocked';report['error']=str(e);save(output,report);return report
    for tag in report['tags'].get('models',[]):
        name=tag['name'];item=dict(name=name,digest=tag.get('digest'),size_bytes=tag.get('size'))
        print(f'Inspecting and probing {name}',file=sys.stderr,flush=True)
        item['cli_show']=command(['ollama','show',name],30)
        try:
            show=api('/api/show',{'model':name},30)
            item['details']=show.get('details');item['capabilities_declared']=show.get('capabilities');item['model_info']=show.get('model_info')
            token=uuid.uuid4().hex
            tool={'type':'function','function':{'name':'read_probe_token','description':'Read the unpredictable integration test token; read only.',
                'parameters':{'type':'object','properties':{},'additionalProperties':False}}}
            messages=[{'role':'user','content':'Call read_probe_token once with no arguments, then repeat the token returned by the tool. Do not guess it.'}]
            parameters={'temperature':0,'seed':42,'num_ctx':4096,'num_predict':256}
            clock=time.perf_counter()
            first=api('/api/chat',dict(model=name,messages=messages,tools=[tool],options=parameters,stream=False,keep_alive='5m'))
            item['probe_first_response']=first
            calls=first.get('message',{}).get('tool_calls',[])
            native=bool(calls) and len(calls)<=4 and all(c.get('function',{}).get('name')=='read_probe_token' and c['function'].get('arguments')=={} for c in calls)
            item['probe_tool_calls']=len(calls);item['duplicate_calls_observed']=len(calls)>1
            if native:
                messages.append(first['message'])
                for call in calls:
                    messages.append({'role':'tool','tool_name':'read_probe_token','tool_call_id':call.get('id',''),'content':json.dumps({'token':token})})
                second=api('/api/chat',dict(model=name,messages=messages,tools=[tool],options=parameters,stream=False,keep_alive='5m'))
                item['probe_final_response']=second
                item['native_tool_compatible']=token in second.get('message',{}).get('content','') and not second['message'].get('tool_calls')
                item['executed_tool']=dict(name='read_probe_token',arguments={},result={'token':token})
            else:item['native_tool_compatible']=False
            item['probe_seconds']=time.perf_counter()-clock;item['parameters']=parameters
            item['runtime']=api('/api/ps',timeout=10)
        except Exception as e:item.update(native_tool_compatible=False,error=str(e))
        # One loaded model at a time; do not evict models from another server.
        report['models'].append(item);save(output,report)
    report['status']='passed' if any(m.get('native_tool_compatible') for m in report['models']) else 'blocked'
    save(output,report);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base-url',default='http://127.0.0.1:11434');p.add_argument('--output')
    args=p.parse_args();r=inspect(args.base_url,args.output)
    print(json.dumps(dict(status=r['status'],models=[dict(name=m['name'],compatible=m.get('native_tool_compatible'),seconds=m.get('probe_seconds')) for m in r['models']]),indent=2))
