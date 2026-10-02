"""Software regression checks only: fixtures do not establish business performance."""
import unittest,tempfile,json,hashlib,io
from datetime import datetime,timezone,timedelta
from pathlib import Path
import pandas as pd
import model_lab as lab
import capabilities as cap
from examples import example

class Corrections(unittest.TestCase):
 def test_critical_path_whole_graph(self):
  g={'source':'a','nodes':{'a':2,'b':3,'c':30,'d':40},'edges':[['a','b'],['c','d']]}
  self.assertEqual(cap.critical_path(g)['output']['duration_min'],70)
  g['edges'] += [['d','c']]
  with self.assertRaises(ValueError):cap.critical_path(g)
 def test_impact_cycle_excludes_source(self):
  r=cap.impact({'source':'a','nodes':{'a':1,'b':2},'edges':[['a','b'],['b','a']]})
  self.assertEqual(r['output']['potentially_affected'],['b'])
 def test_unknowns_and_flaky(self):
  self.assertEqual(cap.run('3.12',{})['status'],'needs_data')
  self.assertEqual(cap.run('3.03',{})['status'],'needs_data')
  p=example('1.04');p['test_attempts'][1]['outcome']='fail'
  self.assertEqual(cap.run('1.04',p)['output']['suspects'],[])
 def test_future_document_excluded(self):
  p=example('1.07');p['documents']=[{'id':'future','text':'package conflict','available_at':'2027-01-01T00:00:00Z'}]
  self.assertEqual(cap.run('1.07',p)['status'],'unknown')
 def test_training_chronology_and_demo_isolation(self):
  old=lab.REGISTRY
  with tempfile.TemporaryDirectory() as d:
   lab.REGISTRY=Path(d)/'models';csv=Path(d)/'verified_fixture.csv'
   rows=[]
   for i in range(100):
    when=pd.Timestamp('2026-01-01',tz='UTC')+timedelta(days=i)
    rows.append({'entity_id':str(i),'group_id':'g'+str(i),'decision_at':when.isoformat(),'features_available_at':when.isoformat(),'label_available_at':(when+timedelta(hours=1)).isoformat(),'failure_category':'dependency' if i%2 else 'infra','log_text':'package version conflict' if i%2 else 'runner disk full'})
   pd.DataFrame(rows).to_csv(csv,index=False)
   rows[-1]['label_available_at']='2027-01-01T00:00:00Z';pd.DataFrame(rows).to_csv(csv,index=False)
   manifest=lab.train_real('1.01',csv,'2026-05-01T00:00:00Z');model,version=lab.version_path('real','1.01');before=hashlib.sha256(model.read_bytes()).hexdigest()
   self.assertEqual(manifest['split']['excluded_after_dataset_as_of'],1)
   self.assertIn('eligible_from',manifest);self.assertIn('data_sha256',manifest)
   self.assertEqual(manifest['mode'],'real');self.assertGreater(manifest['split']['test_rows'],0)
   with self.assertRaises(ValueError):lab.predict('1.01',{'log_text':'package version conflict','decision_at':'2025-06-01T00:00:00Z','features_available_at':'2025-06-01T00:00:00Z'})
   now=datetime.now(timezone.utc).isoformat()
   out=lab.predict('1.01',{'log_text':'package version conflict','decision_at':now,'features_available_at':now})
   self.assertEqual(out['score_type'],'uncalibrated_classifier_score');self.assertEqual(out['version'],version)
   demo=lab.train_demo()
   self.assertEqual(hashlib.sha256(model.read_bytes()).hexdigest(),before)
   self.assertEqual(lab.version_path('real','1.01')[1],version)
   self.assertNotEqual(demo['version'],version)
   rows[0]['features_available_at']='2030-01-01T00:00:00Z';pd.DataFrame(rows).to_csv(csv,index=False)
   with self.assertRaises(ValueError):lab.train_real('1.01',csv,'2026-05-01T00:00:00Z')
  lab.REGISTRY=old
 def test_readiness_strict_boolean(self):
  keys=['artifact','procedure_test','schema_compatibility','dependencies','permissions','health_criteria']
  until=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()
  now=datetime.now(timezone.utc).isoformat();target={'environment':'test','artifact':'image','procedure':'p1'}
  for value in ('false','true',1,0,[],{}):
   p={'decision_at':now,'target_context':target,'rollback_checks':{k:{'passed':value,'evidence_id':k,'valid_until':until,'observed_at':now,'available_at':now,'target_context':target} for k in keys}}
   self.assertEqual(cap.run('3.12',p)['status'],'unknown')
  p={'decision_at':now,'target_context':target,'rollback_checks':{k:{'passed':True,'evidence_id':k,'valid_until':until,'observed_at':now,'available_at':now,'target_context':target} for k in keys}}
  self.assertEqual(cap.run('3.12',p)['status'],'ready_for_human_review')
  p['rollback_checks']['artifact']['passed']=False
  self.assertEqual(cap.run('3.12',p)['status'],'not_ready')
 def test_resolution_maturity(self):
  import copy
  p=copy.deepcopy(example('1.08'));p['documents'][0]['resolution_available_at']='2027-01-01T00:00:00Z'
  out=cap.run('1.08',p)['output']['matches']
  self.assertIsNone(next(x for x in out if x['id']=='old-1')['historical_resolution'])
  del p['documents'][0]['resolution_available_at']
  self.assertIsNone(cap.run('1.08',p)['output']['matches'][0]['historical_resolution'])
 def test_period_and_reference(self):
  import copy
  p=copy.deepcopy(example('4.04'));p['runs'].append({'pipeline_type':'build','status':'failed','duration_min':9,'finished_at':'2027-01-01T00:00:00Z'})
  p['runs'].append({'pipeline_type':'build','status':'running','duration_min':1})
  out=cap.run('4.04',p)['output'];self.assertEqual(out['by_type']['build']['count'],2)
  self.assertEqual(out['excluded']['outside_period'],1)
  self.assertEqual(cap.run('3.04',{'expected_config':{},'observed_config':{}})['status'],'needs_data')
 def test_timestamp_and_observation_validation(self):
  for x in ('2026-01-01','2026-01-01T12:00:00'):
   with self.assertRaises(ValueError):cap.timestamp(x)
  self.assertEqual(cap.timestamp('2026-01-01T01:00:00+01:00').hour,0)
  p={'decision_at':'2026-03-01T00:00:00Z','observations':[{'id':'bad','observed_at':'2026-02-02T00:00:00Z','available_at':'2026-02-01T00:00:00Z'}]}
  with self.assertRaises(ValueError):cap.run('2.02',p)
  self.assertEqual(cap.run('3.03',{'scan_complete':'false'})['status'],'needs_data')
 def test_catalog_and_all_source_examples(self):
  rows=lab.catalog();self.assertEqual(len(rows),27);self.assertEqual(sum(r['status']=='selected' for r in rows),15)
  for aid in lab.SOURCE_IDS:
   out=lab.predict(aid,example(aid));self.assertEqual(out['input_provenance'],'fixture')
  self.assertEqual(lab.predict('2.07',{})['status'],'not_implemented')
 def test_training_route_removed_without_network(self):
  from server import Handler
  handler=Handler.__new__(Handler);handler.path='/api/train';handler.headers={'Content-Length':'2'};handler.rfile=io.BytesIO(b'{}');captured=[]
  handler.sendj=lambda obj,status=200:captured.append((obj,status))
  handler.do_POST();self.assertEqual(captured[0][1],404)

if __name__=='__main__':unittest.main()
