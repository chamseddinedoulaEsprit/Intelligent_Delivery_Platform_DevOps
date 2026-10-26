"""Integrity checks on actual development data; no network, no test-partition read."""
import json
import unittest
from training_kaggle.extraction101_eval_common import load_dev,score,line_span,summary
from training_kaggle.evaluate_extraction101_ollama import guard

class ExtractionChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.row=load_dev('data/1_01')[0]['train'][0]
    def test_gold_quote_accepted(self):
        value={'status':'ok','quote':self.row['target']['evidence'][0]['quote'],'start_line':None,'end_line':None,'authorizes_execution':False}
        result=guard(json.dumps(value),self.row)
        self.assertEqual(result['status'],'candidate_accepted')
        self.assertEqual(score(self.row,result['span'])['exact_span'],1.)
    def test_invented_quote_rejected(self):
        quote='__NOT_IN_THIS_LOG_8cef8c9f__';self.assertNotIn(quote,self.row['input']['log'])
        result=guard(json.dumps({'status':'ok','quote':quote,'start_line':None,'end_line':None,'authorizes_execution':False}),self.row)
        self.assertEqual(result['reason'],'quote_not_unique_or_absent')
    def test_execution_authorization_rejected(self):
        value={'status':'abstain','quote':None,'start_line':None,'end_line':None,'authorizes_execution':True}
        self.assertEqual(guard(json.dumps(value),self.row)['reason'],'invalid_schema')
    def test_invalid_json_rejected(self):self.assertEqual(guard('{',self.row)['reason'],'invalid_json')
    def test_bad_line_rejected(self):
        value={'status':'ok','quote':None,'start_line':999999,'end_line':999999,'authorizes_execution':False}
        self.assertEqual(guard(json.dumps(value),self.row)['reason'],'line_reference_out_of_bounds')
    def test_abstention_distinct_from_rejection(self):
        value={'status':'abstain','quote':None,'start_line':None,'end_line':None,'authorizes_execution':False}
        self.assertEqual(guard(json.dumps(value),self.row)['status'],'model_abstained')
        self.assertEqual(score(self.row,None)['char_f1'],0.)
    def test_project_bootstrap_retains_project(self):
        r={'id':self.row['id'],'project':self.row['project'],'metrics':dict.fromkeys(('exact_span','char_f1','gold_contained'),1.)}
        result=summary([r],draws=100)
        self.assertEqual(result['char_f1']['project_bootstrap_95'],[1.,1.])

if __name__=='__main__':unittest.main()
