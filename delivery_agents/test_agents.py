import copy
import tempfile
import unittest
from pathlib import Path
from .catalog import SPECS
from .examples import example, NOW
from .operations import compute
from .audit import append

EXPECTED={'1.01':'configuration','1.02':'scored','1.03':'estimated','1.04':'suspected_flaky',
 '1.07':'retrieved','1.08':'recommendations','1.09':'candidates','2.01':'bounded','2.02':'evidence_dossier',
 '2.03':'localized','2.08':'ranked','2.07':'simulation_passed','2.06':'scored','2.11':'preferences_learned',
 '2.04':'approval_required','2.09':'denied','2.14':'audited','3.01':'scored','3.02':'scored','3.03':'blocked',
 '3.04':'differences','3.05':'misconfiguration','3.12':'unknown','3.06':'coverage_gaps',
 '4.01':'forecast','4.02':'propagated','4.03':'anomaly_signal','4.04':'descriptive','4.05':'sla_estimate','4.09':'critical_path','4.10':'impact_mapped'}

class Agents(unittest.TestCase):
 def test_all_31_expected_decisions(self):
  self.assertEqual(set(SPECS),set(EXPECTED))
  with tempfile.TemporaryDirectory() as tmp:
   for aid,decision in EXPECTED.items():
    with self.subTest(aid=aid):
     p=example(aid);before=copy.deepcopy(p);r=compute(aid,p,audit_path=Path(tmp)/'audit.jsonl')
     self.assertEqual(r['decision'],decision);self.assertFalse(r['authorizes_execution']);self.assertEqual(p,before)
 def test_missing_never_becomes_success(self):
  for aid in SPECS:self.assertEqual(compute(aid,{})['status'],'needs_data')
 def test_temporal_diagnosis(self):
  p=example('1.01');p['logs'][0]['available_at']='2027-01-01T00:00:00Z'
  self.assertEqual(compute('1.01',p)['decision'],'unknown')
 def test_conflicting_mechanisms(self):
  p=example('1.01');p['logs'][0]['text']+='; no space left on device'
  self.assertEqual(compute('1.01',p)['decision'],'unknown')
 def test_localization_is_config_path(self):
  r=compute('2.03',example('2.03'));self.assertEqual(r['data']['ranked_locations'][0]['location'],'/services/vote/redis/db')
 def test_flaky_requires_same_seed(self):
  p=example('1.04');p['test_attempts'][1]['seed']=43
  self.assertEqual(compute('1.04',p)['decision'],'no_mixed_outcomes')
 def test_coverage_unknown_not_zero(self):
  p=example('3.06');p['covered_lines']={}
  self.assertEqual(compute('3.06',p)['decision'],'unknown')
  p['coverage_commit_id']='other';self.assertEqual(compute('3.06',p)['status'],'needs_data')
 def test_partial_scan_not_clean(self):
  p=example('3.03');p['scan']['complete']=False
  self.assertEqual(compute('3.03',p)['status'],'needs_data')
 def test_graph_and_blocking(self):
  p=example('4.09');self.assertEqual(compute('4.09',p)['data']['duration_min'],21)
  p['pipeline_graph']['edges'].append({'from':'release','to':'build','kind':'hard'})
  with self.assertRaises(ValueError):compute('4.09',p)
  p=example('4.02');p['pipeline_graph']['edges'][0]['kind']='soft'
  self.assertEqual(compute('4.02',p)['data']['blocked_by_hard_dependencies'],[])
 def test_group_purge(self):
  p=example('1.02');r=compute('1.02',p)['data']
  self.assertFalse(set(r['training_groups']) & set(r['holdout_groups']))
  p['history'][0]['features_available_at']='2026-10-02T00:00:00Z'
  with self.assertRaises(ValueError):compute('1.02',p)
 def test_audit_idempotence_redaction_integrity(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'audit.jsonl';event={'id':'1','password':'secret'}
   r=append(path,event,NOW);self.assertEqual(r['entry']['event']['password'],'[REDACTED]')
   self.assertTrue(append(path,event,NOW)['duplicate'])
   path.write_text(path.read_text().replace('REDACTED','MODIFIED'))
   with self.assertRaises(ValueError):append(path,{'id':'2'},NOW)

if __name__=='__main__':unittest.main()
