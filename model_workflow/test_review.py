import copy
import json
import unittest
from platform_lab.tools import execute,example
from .semantic import context,review,equal
from .review_v2 import propose

class ReviewTests(unittest.TestCase):
    def check(self,aid,decision,reason='',mutate=None,claims=None):
        p=example(aid)
        if mutate:mutate(p)
        c=execute(aid,p);e=context(aid,p,c)
        proposal={'decision':decision,'evidence_id':'E-test','reason':reason,'next_check':'Vérifier les données du contexte.'}
        if claims is not None:proposal['claims']=claims
        return review(aid,p,c,proposal,e,'E-test',require_claims=claims is not None)
    def test_boolean_misreading_even_with_agreement(self):
        r=self.check('2.01','bounded','The action is destructive and irreversible.')
        self.assertTrue(r['decision_agreement']);self.assertEqual(r['semantic_status'],'contradiction_detected')
        self.assertTrue(any(i['code']=='boolean_text' for i in r['issues']))
    def test_missing_lines_cannot_be_gaps(self):
        r=self.check('3.06','coverage_gaps',mutate=lambda p:p.pop('changed_lines'))
        self.assertTrue(any(i['code']=='decision_semantics' for i in r['issues']))
    def test_unknown_rollback_is_not_failed(self):
        r=self.check('3.12','not_ready');self.assertTrue(r['issues'])
    def test_anomaly_arithmetic_catches_wrong_decision(self):
        self.assertTrue(self.check('4.03','within_baseline')['issues'])
    def test_anomaly_boundary_equal_is_normal(self):
        r=self.check('4.03','within_baseline',mutate=lambda p:p.update(observed_value=15,minimum_delta=5))
        self.assertFalse(r['issues'])
    def test_survival_explanation_error_detected_despite_agreement(self):
        r=self.check('1.03','estimated','The survival curve indicates that at age 5, there is an estimated probability of 0.2 for the incident to still be ongoing.')
        self.assertTrue(r['decision_agreement']);self.assertTrue(any(i['code']=='survival_text' for i in r['issues']))
    def test_survival_value_at_age_is_initial_before_first_event(self):
        p=example('1.03');e=context('1.03',p,execute('1.03',p))
        self.assertEqual(e['facts']['/derived/survival_at_age']['value'],'1.0')
    def test_claim_path_and_value_both_checked(self):
        r=self.check('2.01','bounded',claims=[{'path':'/input/action/destructive','value':'true'},{'path':'/invented','value':'0'}])
        self.assertEqual(len(r['claims_checked']),2);self.assertFalse(any(c['passed'] for c in r['claims_checked']))
    def test_explicit_false_not_coerced_to_zero(self):
        self.assertFalse(equal('0','false'));self.assertFalse(equal('false','null'));self.assertTrue(equal('0.6000','0.6'))
    def test_unreferenced_number_is_review_flag(self):
        r=self.check('2.01','bounded','La valeur de risque est 987654.');self.assertIn('987654',r['unmatched_text_numbers'])
    def test_no_expected_label_in_context(self):
        p=example('2.01');e=context('2.01',p,execute('2.01',p))
        self.assertNotIn('risk_tier',e['specialist_data']);self.assertNotIn('decision',e['specialist_data']);self.assertNotIn('expected_decision',e)
    def test_model_response_is_preserved_when_semantically_wrong(self):
        class Client:
            def chat(self,payload,timeout):
                self.payload=payload;request=json.loads(payload['messages'][0]['content'])
                return {'message':{'content':json.dumps({'decision':'high','evidence_id':request['evidence_id'],
                    'reason':'L’action est destructive.','next_check':'Vérifier les contrôles.',
                    'claims':[{'path':'/input/action/destructive','value':'true'}]})},'done_reason':'stop'}
        client=Client();p=example('2.01');result=propose('2.01',p,execute('2.01',p),{'kind':'fictional'},client=client)
        self.assertEqual(result['proposal']['decision'],'high');self.assertEqual(result['status'],'semantic_issue')
        self.assertFalse(result['authorizes_execution']);self.assertNotIn('tools',client.payload)
    def test_forged_reference_is_retained_and_flagged(self):
        p=example('2.01');c=execute('2.01',p)
        r=review('2.01',p,c,{'decision':'bounded','evidence_id':'invented','reason':'Les données sont présentes.','next_check':'Vérifier les preuves.'},context('2.01',p,c),'actual',False)
        self.assertFalse(r['reference_valid'])

if __name__=='__main__':unittest.main()
