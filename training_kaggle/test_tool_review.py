import json
import unittest
from training_kaggle.tool_review import messages,validate


class ToolReviewTests(unittest.TestCase):
    def test_disagreement_and_forged_reference_are_preserved(self):
        computed={'decision':'bounded','authorizes_execution':False}
        raw=json.dumps({'task':'2.01','decision':'high','evidence_ids':['forged'],
            'explanation':'Contradictory explanation','next_check':'Review','authorizes_execution':True})
        result=validate(raw,'2.01',computed,'Eactual')
        self.assertEqual(result['status'],'invalid')
        self.assertEqual(result['raw_response'],raw)
        self.assertEqual(result['parsed_response']['decision'],'high')
        self.assertIn('reference_mismatch',result['errors'])
        self.assertIn('execution_forbidden',result['errors'])

    def test_concordance_requires_human_review(self):
        computed={'decision':'bounded','authorizes_execution':False}
        raw=json.dumps({'task':'2.01','decision':'bounded','evidence_ids':['Eactual'],
            'explanation':'Risque encadré selon les contrôles fournis.', 'next_check':'Revue humaine.',
            'authorizes_execution':False})
        self.assertEqual(validate(raw,'2.01',computed,'Eactual')['status'],'review_required')
        self.assertEqual(len(messages('2.01',computed,'Eactual')),2)


if __name__=='__main__':unittest.main()
