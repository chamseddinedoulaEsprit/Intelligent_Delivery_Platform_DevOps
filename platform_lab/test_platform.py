import copy
import json
import tempfile
import threading
import time
import unittest
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from delivery_agents.catalog import SPECS
from delivery_agents.operations import FEATURES
from delivery_agents.test_agents import EXPECTED
from .contracts import validate_input,ContractError
from .tools import execute,example
from .store import Store,utc
from .models import Registry
from .api import Runtime,Server

class ContractsAndTools(unittest.TestCase):
 def test_all_31_strict_nominal(self):
  with tempfile.TemporaryDirectory() as tmp:
   for aid in SPECS:
    with self.subTest(aid=aid):
     p=example(aid);before=copy.deepcopy(p)
     r=execute(aid,p,audit_path=Path(tmp)/'audit.jsonl')
     self.assertEqual(r['computed']['decision'],'needs_data' if aid in FEATURES else EXPECTED[aid])
     self.assertEqual(p,before);self.assertFalse(r['source_verified']);self.assertFalse(r['authorizes_execution'])
 def test_all_31_missing_unknown_and_invalid(self):
  for aid in SPECS:
   with self.subTest(aid=aid):
    self.assertEqual(execute(aid,{})['computed']['status'],'needs_data')
    p=example(aid);p['decision_at']=None;r=execute(aid,p)
    self.assertEqual(r['computed']['data']['unknown_fields'],['decision_at'])
    p=example(aid);p['decision_at']='2026-10-03T12:00:00'
    with self.assertRaises(ContractError):execute(aid,p)
    p=example(aid);p['unexpected']='injected'
    with self.assertRaises(ContractError):execute(aid,p)
 def test_identity_mismatch(self):
  p=example('1.01');p['logs'][0]['run_id']='other-run'
  with self.assertRaises(ContractError):execute('1.01',p)
 def test_negative_domains_and_version(self):
  p=example('3.01');p['features']['changed_line_coverage_pct']=101
  with self.assertRaises(ContractError):execute('3.01',p)
  p=example('3.06');p['covered_lines']['app.py']=[True]
  with self.assertRaises(ContractError):execute('3.06',p)
  p=example('3.06');p['coverage_commit_id']='other'
  self.assertEqual(execute('3.06',p)['computed']['decision'],'needs_data')
 def test_chronology_and_contradiction(self):
  p=example('2.02');p['observations'].append({'id':'later','statement':'Redis accepted index','observed_at':p['decision_at'],
      'available_at':p['decision_at'],'contradicts':['log-1']})
  p['observations'].reverse();r=execute('2.02',p)['computed']['data']
  self.assertEqual(r['facts'][0]['id'],'log-1');self.assertEqual(len(r['contradictions']),1);self.assertIsNone(r['confirmed_cause'])
  p=example('2.03');p['components'][0]['contradiction_signatures']=['redis db=99','DB index is out of range']
  self.assertEqual(execute('2.03',p)['computed']['decision'],'unknown')
 def test_persistence_deduplication(self):
  with tempfile.TemporaryDirectory() as tmp:
   store=Store(Path(tmp)/'db.sqlite');p=example('4.03');p['persistence_count']=2
   self.assertEqual(execute('4.03',p,store=store)['computed']['status'],'needs_data')
   p['recent_values']=[{'value':10,'context':p['context'],'available_at':'2026-10-03T11:45:00Z'}]
   self.assertEqual(execute('4.03',p,store=store)['computed']['decision'],'transient_deviation')
   p['recent_values'][0]['value']=30
   self.assertEqual(execute('4.03',p,store=store)['computed']['decision'],'anomaly_signal')
   self.assertEqual(execute('4.03',p,store=store)['computed']['decision'],'duplicate_episode')
 def test_future_not_used(self):
  p=example('1.01');p['logs'][0]['available_at']='2030-01-01T00:00:00Z'
  self.assertEqual(execute('1.01',p)['computed']['decision'],'unknown')

class StorageAndModels(unittest.TestCase):
 def test_backup_restore_redaction_duplicate_and_recovery(self):
  with tempfile.TemporaryDirectory() as tmp:
   s=Store(Path(tmp)/'db.sqlite')
   r=s.event('e1','logs',{'text':'password=unsafe token=hidden','token':'hidden'},{},{'verified':False})
   self.assertFalse(r['verified']);self.assertTrue(s.event('e1','logs',{'text':'password=unsafe token=hidden','token':'hidden'},{},{'verified':False})['duplicate'])
   with s.connect() as db:self.assertNotIn('unsafe',db.execute('SELECT raw_json FROM events').fetchone()[0])
   s.create_job('j1','owner',{'input':'data'});s.update_job('j1',state='running')
   self.assertEqual(s.recover(),['j1']);self.assertEqual(s.job('j1')['state'],'interrupted')
   backup=Path(tmp)/'backup.sqlite';s.backup(backup)
   restored=Store(backup);self.assertEqual(restored.counts(),s.counts());self.assertEqual(restored.integrity()['events_checked'],1)
 def test_offline_model_training_separate_from_inference(self):
  with tempfile.TemporaryDirectory() as tmp:
   s=Store(Path(tmp)/'db.sqlite');registry=Registry(Path(tmp)/'models',s);p=example('1.02')
   with self.assertRaises(ValueError):registry.train('1.02',p)
   manifest=registry.train('1.02',p,allow_fixture=True)
   parts=list(manifest['partition_groups'].values())
   for i,a in enumerate(parts):
    for b in parts[i+1:]:self.assertFalse(set(a)&set(b))
   p.update(model_version=manifest['version'],decision_at=utc())
   r=execute('1.02',p,registry=registry)
   self.assertEqual(r['computed']['decision'],'scored');self.assertFalse(r['computed']['data']['production_approved'])
   p['_fixture']=False;self.assertEqual(execute('1.02',p,registry=registry)['computed']['status'],'needs_data')

class API(unittest.TestCase):
 def test_auth_roles_quota_jobs_cancellation_and_load(self):
  with tempfile.TemporaryDirectory() as tmp:
   runtime=Runtime(tmp,queue_size=4);server=Server(('127.0.0.1',0),runtime)
   thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
   base='http://127.0.0.1:'+str(server.server_port)
   op=next(a['token'] for a in runtime.auth if a['role']=='operator');viewer=next(a['token'] for a in runtime.auth if a['role']=='viewer')
   def req(path,token=None,body=None):
    headers={'Content-Type':'application/json'}
    if token:headers['Authorization']='Bearer '+token
    request=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
    with urllib.request.urlopen(request,timeout=8) as response:return response.status,json.load(response)
   try:
    self.assertEqual(req('/health/live')[0],200)
    with self.assertRaises(urllib.error.HTTPError) as err:req('/api/agents')
    self.assertEqual(err.exception.code,401)
    with self.assertRaises(urllib.error.HTTPError) as err:req('/api/agent-run',viewer,{'id':'1.01','data':example('1.01')})
    self.assertEqual(err.exception.code,403)
    self.assertEqual(len(req('/api/agents',op)[1]),31)
    with ThreadPoolExecutor(max_workers=4) as pool:self.assertTrue(all(code==200 for code,data in pool.map(lambda _:req('/health/live'),range(16))))
    key=req('/api/agent-run',op,{'id':'1.01','data':example('1.01'),'mode':'tools'})[1]['job_id']
    deadline=time.monotonic()+10
    while time.monotonic()<deadline:
     job=req('/api/jobs/'+key,op)[1]
     if job['state']=='completed':break
     time.sleep(.1)
    self.assertEqual(job['state'],'completed');self.assertEqual(job['result']['results'][0]['computed']['decision'],'configuration')
    with self.assertRaises(urllib.error.HTTPError) as err:req('/api/jobs/'+key,viewer)
    self.assertEqual(err.exception.code,403)
    self.assertTrue(req('/api/jobs/'+key+'/cancel',op,{})[1]['cancel_requested'])
    for i in range(60):runtime.quota('quota-test')
    self.assertFalse(runtime.quota('quota-test'))
   finally:server.shutdown();server.server_close();runtime.queue.put(None);runtime.worker.join(5);runtime.instance_lock.close()

if __name__=='__main__':unittest.main()
