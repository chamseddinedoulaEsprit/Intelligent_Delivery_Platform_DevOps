import unittest
from .score_review import review

class ScoreTests(unittest.TestCase):
    def test_numeric_explanation_contract_is_explicit_and_not_silently_repaired(self):
        from .review_v21 import propose
        class Client:
            def chat(self,payload,timeout):
                self.payload=payload
                return {'message':{'content':'{"decision":"needs_data"}'}}
        client=Client()
        c={'computed':{'data':{'class_score':0.7,'model_version':'owned'},'required':[],'decision':'scored'}}
        result=propose('1.02',{},c,{'kind':'fictional'},client=client)
        self.assertEqual(client.payload['format']['properties']['decision']['enum'],['scored'])
        self.assertEqual(result['decision_owner'],'specialized_registry')
        self.assertTrue(result['decision_forced_to_specialist'])
        self.assertEqual(result['status'],'blocked')
        self.assertIn('needs_data',result['response']['message']['content'])
    def test_available_uncalibrated_score_does_not_mean_missing(self):
        for aid in ('1.02','2.06','3.01','3.02'):
            for score in (0,0.6,1):
                c={'computed':{'data':{'class_score':score,'model_version':'owned-version'},'required':[],'decision':'scored'}}
                p={'decision':'needs_data','evidence_id':'E','reason':'Le score est non calibré.','next_check':'Vérifier les données.'}
                result=review(aid,{},c,p,{'facts':{}},'E',False)
                self.assertTrue(any(i['code']=='available_score' for i in result['issues']))
                self.assertEqual(p['decision'],'needs_data')
    def test_real_missing_is_not_fabricated_score(self):
        c={'computed':{'data':{},'required':['model_version'],'decision':'needs_data'}}
        p={'decision':'needs_data','evidence_id':'E','reason':'Les données manquent.','next_check':'Vérifier la version.'}
        self.assertFalse(review('1.02',{},c,p,{'facts':{}},'E',False)['issues'])

if __name__=='__main__':unittest.main()
