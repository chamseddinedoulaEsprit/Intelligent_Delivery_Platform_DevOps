import json
import unittest
from pathlib import Path
from .review_campaign import verify,ROOT

class FrozenSplitTests(unittest.TestCase):
    def test_known_failure_families_never_enter_final_partition(self):
        directory=ROOT/'lab/results/review-v2-20261005/final01'
        if not directory.exists():self.skipTest('Local frozen campaign absent')
        cases,manifest=verify(directory);known={'1.03','2.01','3.06','3.12','4.03'}
        self.assertTrue(all(c['split']=='development' for c in cases if c['idea'] in known))
        families={}
        for c in cases:families.setdefault(c['family'],set()).add(c['split'])
        self.assertTrue(all(len(s)==1 for s in families.values()))
    def test_expected_labels_never_appear_in_archived_requests(self):
        files=list((ROOT/'lab/results/review-v2-20261005/final01/paired').glob('*.json'))
        if not files:self.skipTest('No archived actual model call')
        for file in files:
            row=json.loads(file.read_text())
            for msg in row.get('request',{}).get('messages',[]):
                evidence=json.loads(msg['content'])
                self.assertNotIn('expected_decision',evidence);self.assertNotIn('expected',evidence)
                self.assertNotIn('decision',evidence['observations']['specialist_data'])

if __name__=='__main__':unittest.main()
