"""Synthetic unit fixtures only; none are actual review assertions."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from training_kaggle.localization_contract import inspect


def fixture(split,repo):
    request={'task':'fault_localization','incident_id':repo+'-fixture',
        'tool_outputs':{'candidates':[{'file':'A.java'}]},'evidence':[{'id':'e1'}]}
    answer={'task':'fault_localization','status':'candidate','ranked_files':['A.java'],
        'evidence_ids':['e1'],'explanation':'Unit-test fixture','confidence':None,'authorizes_execution':False}
    return {'schema_version':'localization-reviewed-v1','split':split,'source_dataset':'Defects4J',
        'source_revision':'fixture','supervision_regime':'human_reviewed','training_approved':True,
        'review':{'status':'approved','reviewer':'UNIT_TEST_FIXTURE','justification':'Synthetic test',
            'reviewed_at':'2026-10-10T00:00:00Z'},'license_review':'approved','privacy_review':'approved',
        'sample_id':repo,'family_id':repo,'repository_id':repo,'source_queue_sha256':'fixture',
        'messages':[{'role':'system','content':'Fixture'},{'role':'user','content':json.dumps(request)},
            {'role':'assistant','content':json.dumps(answer)}]}


class ContractTests(unittest.TestCase):
    def check(self,train,validation):
        with tempfile.TemporaryDirectory() as tmp:
            for split,row in [('train',train),('validation',validation)]:
                (Path(tmp)/(split+'.jsonl')).write_text(json.dumps(row)+'\n',encoding='utf-8')
            return inspect(tmp)

    def test_valid_fixture(self):
        self.assertEqual(len(self.check(fixture('train','Cli'),fixture('validation','Chart'))['train']),1)

    def test_reject_draft(self):
        row=fixture('train','Cli');row['training_approved']=False
        with self.assertRaisesRegex(ValueError,'not admitted'):self.check(row,fixture('validation','Chart'))

    def test_reject_heldout(self):
        with self.assertRaisesRegex(ValueError,'Held-out'):self.check(fixture('train','Time'),fixture('validation','Chart'))

    def test_reject_oracle(self):
        row=fixture('train','Cli');request=json.loads(row['messages'][1]['content']);request['patch_touched_files']=['A.java']
        row['messages'][1]['content']=json.dumps(request)
        with self.assertRaisesRegex(ValueError,'Oracle'):self.check(row,fixture('validation','Chart'))

    def test_reject_unknown_target(self):
        row=fixture('train','Cli');answer=json.loads(row['messages'][2]['content']);answer['ranked_files']=['B.java']
        row['messages'][2]['content']=json.dumps(answer)
        with self.assertRaisesRegex(ValueError,'Invalid target'):self.check(row,fixture('validation','Chart'))


if __name__=='__main__':unittest.main()
