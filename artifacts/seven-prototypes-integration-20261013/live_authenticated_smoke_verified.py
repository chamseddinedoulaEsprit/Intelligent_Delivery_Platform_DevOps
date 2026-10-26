"""Real loopback smoke. Credentials stay in memory and are never logged."""
import json,os,time,urllib.request
from pathlib import Path
root=Path.cwd();out=root/'artifacts/seven-prototypes-integration-20261013'
auth_path=Path(os.environ.get('IDP_HARD_AUTH_FILE',str(root/'lab/results/hardened-service/auth.json')))
accounts=json.loads(auth_path.read_text())['accounts']
token=next(a['token'] for a in accounts if a['role'] in ('operator','admin'))
def call(path,data=None):
 headers={'Authorization':'Bearer '+token}
 if data is not None:headers['Content-Type']='application/json'
 request=urllib.request.Request('http://127.0.0.1:8005'+path,headers=headers,data=None if data is None else json.dumps(data,allow_nan=False).encode())
 with urllib.request.urlopen(request,timeout=10) as response:return response.status,json.load(response)
from pipeline_prototypes.service import ENDPOINTS
from platform_lab.store import clean
inputs={k:{} for k in ENDPOINTS}
# Actual pre-run TRAIN feature row only; no read of either test partition.
row=json.loads((root/'artifacts/seven-prototypes-20261013/pipeline-failure-ml-attempt2/train.jsonl').read_text().splitlines()[0])
from pipeline_prototypes.preprocessing import FEATURES
inputs['predict-pipeline-failure']={key:row[key] for key in FEATURES}
# A real licensed configuration pair, selected solely by supported shape and secret guard.
for line in (root/'pipeline_prototypes/data/raw/cfgdrift-v1/instances.jsonl').read_text().splitlines():
 r=json.loads(line)
 if r['metadata']['owner']=='hashicorp':continue
 if not all(isinstance(r[side].get('tree'),dict) and r[side].get('parse_ok') for side in ('before','after')):continue
 body={'expected_config':r['before']['tree'],'current_config':r['after']['tree'],'reference_version':r['metadata']['commit']}
 if clean(body)==body and len(json.dumps(body))<500000:inputs['detect-config-drift']=body;break
rows=[]
for route,idea in ENDPOINTS.items():
 start=time.perf_counter();code,queued=call('/analysis/'+route,inputs[route]);assert code==202
 deadline=time.monotonic()+90
 while time.monotonic()<deadline:
  _,job=call('/api/jobs/'+queued['job_id'])
  if job['state'] in ('completed','failed','cancelled'):break
  time.sleep(.2)
 else:raise RuntimeError('local_smoke_deadline')
 result=job['result'];assert result['authorizes_execution'] is False
 rows.append({'idea':idea,'route':route,'job_id':queued['job_id'],'state':job['state'],'status':result['status'],'source':result['validation']['source'],'elapsed_s':time.perf_counter()-start,'error_type':result.get('analysis',{}).get('error_type'),'input_origin':'actual_GADFPD_train_features' if idea=='1.02' else 'actual_cfgdrift_pair' if idea=='3.04' else 'empty_data_behavior_check','test_101_opened':False})
(out/'authenticated-live-smoke-verified.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
