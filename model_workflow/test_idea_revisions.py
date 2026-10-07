import unittest
from .idea_revisions import contract
from .score_review import review

class RevisionTests(unittest.TestCase):
    def test_unconfirmed_cause_does_not_make_dossier_absent(self):
        c={'computed':{'data':{'facts':[{'id':'observed'}],'confirmed_cause':None},'required':[],'decision':'evidence_dossier'}}
        p={'decision':'needs_data','reason':'Pas de cause confirmée.','next_check':'Vérifier.','evidence_id':'E'}
        v=review('2.02',{},c,p,{'facts':{}},'E',False)
        self.assertTrue(any(i['code']=='computed_result_available' for i in v['issues']))
    def test_descriptive_result_is_not_missing_because_cohort_is_small(self):
        c={'computed':{'data':{'cohorts':{'probe':{'count':1}}},'required':[],'decision':'descriptive'}}
        p={'decision':'needs_data','reason':'Pas assez pour une tendance.','next_check':'Vérifier.','evidence_id':'E'}
        v=review('4.04',{},c,p,{'facts':{}},'E',False)
        self.assertTrue(any(i['code']=='computed_result_available' for i in v['issues']))
    def test_public_ssh_does_not_prove_no_authentication(self):
        c={'computed':{'data':{'findings':[{'rule':'public_ssh'}]},'required':[],'decision':'misconfiguration'}}
        p={'decision':'misconfiguration','reason':"Tout le monde peut se connecter à l'hôte sans authentification.",'next_check':'Vérifier.','evidence_id':'E'}
        v=review('3.05',{},c,p,{'facts':{}},'E',False)
        self.assertTrue(any(i['code']=='network_not_authentication' for i in v['issues']))
    def test_rejected_action_is_not_counted_as_admissible(self):
        c={'computed':{'data':{'ranked':[{'id':'allowed'}],'rejected':[{'id':'forbidden'}]},'required':[],'decision':'ranked'}}
        p={'decision':'ranked','reason':'Les deux candidats sont admissibles.','next_check':'Vérifier.','evidence_id':'E'}
        v=review('2.08',{},c,p,{'facts':{}},'E',False)
        self.assertTrue(any(i['code']=='admissible_count' for i in v['issues']))
    def test_available_retrieval_is_not_missing(self):
        for aid,decision in [('1.07','retrieved'),('1.08','recommendations')]:
            c={'computed':{'data':{'matches':[{'id':'incident-A'}]},'required':[],'decision':decision}}
            p={'decision':'needs_data','reason':'Pas de corpus.','next_check':'Vérifier.','evidence_id':'E'}
            v=review(aid,{},c,p,{'facts':{}},'E',False)
            self.assertTrue(any(i['code']=='retrieval_available' for i in v['issues']))
            self.assertEqual(p['decision'],'needs_data')
    def test_retrieval_contract_anchors_actual_source(self):
        c={'computed':{'data':{'matches':[{'id':'old-incident','historical_resolution':'Original English procedure'}]},'required':[],'decision':'recommendations'}}
        e={'facts':{'/data/matches/0/id':{'value':'old-incident'}}}
        schema={'properties':{'decision':{},'reason':{},'claims':{},'next_check':{}}}
        meta=contract('1.08',c,e,schema)
        self.assertEqual(schema['properties']['claims']['items']['properties']['value']['enum'],['old-incident'])
        self.assertEqual(meta['decision_owner'],'specialized_retrieval')
        self.assertEqual(c['computed']['data']['matches'][0]['historical_resolution'],'Original English procedure')
    def test_missing_retrieval_does_not_invent_matches(self):
        c={'computed':{'data':{},'required':['documents'],'decision':'needs_data'}}
        e={'facts':{'/availability/documents':{'value':'absent'}}}
        s={'properties':{'decision':{},'reason':{},'claims':{},'next_check':{}}}
        contract('1.07',c,e,s)
        self.assertEqual(s['properties']['decision']['enum'],['needs_data'])
        self.assertIn('documents',s['properties']['reason']['enum'][0])

if __name__=='__main__':unittest.main()
