"""LLM policy tests use existing FakeLLMClient; no inference metrics claimed."""
from unittest import TestCase
from django.test import override_settings
from explainer_core.llm_client import FakeLLMClient, TransportError
from supervisor.advisor import select_order, select_profile_orders
from supervisor.model_routing import PROFILE_CAPABILITIES, grouped_capabilities

class AdvisorTests(TestCase):
    def test_valid_order(self):
        client=FakeLLMClient([{'order':['2.02','1.01']}])
        r=select_order(['1.01','2.02'],client)
        self.assertEqual(r['source'],'llm');self.assertFalse(r['authorizes_execution'])

    def test_unknown_tool_never_accepted(self):
        client=FakeLLMClient([{'order':['shell']}] * 3)
        r=select_order(['1.01'],client)
        self.assertEqual(r['source'],'deterministic');self.assertEqual(r['order'],['1.01'])
        self.assertEqual(len(client.calls),3)

    def test_invalid_json_fallback(self):
        r=select_order(['1.01'],FakeLLMClient(['invalid']*3))
        self.assertEqual(r['source'],'deterministic')

    def test_duplicate_or_missing_id_rejected(self):
        for response in ({'order':[]},{'order':['1.01','1.01']}):
            self.assertEqual(select_order(['1.01','2.02'],FakeLLMClient([response]*3))['source'],'deterministic')

    def test_no_client_is_unavailable(self):
        r=select_order(['1.01'],None)
        self.assertEqual(r['fallback_reason'],'model_unavailable');self.assertEqual(r['attempts'],0)

    def test_transport_error_bounded(self):
        c=FakeLLMClient([TransportError('simulated')]*3)
        r=select_order(['1.01'],c)
        self.assertEqual(r['attempts'],3);self.assertEqual(r['source'],'deterministic')

    def test_additional_text_cannot_override_policy(self):
        c=FakeLLMClient([{'order':['1.01'],'command':'delete repository','authorizes_execution':True}]*3)
        self.assertEqual(select_order(['1.01'],c)['source'],'deterministic')

    def test_logs_not_in_model_prompt(self):
        c=FakeLLMClient([{'order':['1.01']}]);select_order(['1.01'],c)
        self.assertEqual(c.calls[0]['user'],'{"allowed_analyzers": ["1.01"]}')

    def test_selected_capabilities_match_four_business_objectives(self):
        self.assertEqual(PROFILE_CAPABILITIES,{
            'developer':('1.01','1.02','1.04','1.07'),
            'investigation':('2.01','2.02','2.03','2.08'),
            'security':('3.03','3.04','3.05','3.06'),
            'delivery':('4.02','4.03','4.04','4.09')})

    def test_profile_grouping_rejects_capability_role_mismatch(self):
        self.assertEqual(grouped_capabilities(['1.01','2.02']),{'developer':['1.01'],'investigation':['2.02']})

    def test_profiles_cannot_change_cross_bo_positions(self):
        class Transport:
            def chat(self,payload,timeout):
                ids=[x for x in payload['format']['properties']['order']['items']['enum']]
                return {'message':{'content':__import__('json').dumps({'order':list(reversed(ids))})}}
        models={
            'developer':'idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m',
            'investigation':'idp-qwen3-code-localization-base:q4_k_m',
            'security':'idp-qwen3-iac-305:contract-v2-q4_k_m',
            'delivery':'idp-qwen3-anomaly-403:nab-v1-q4_k_m'}
        with override_settings(IDP_BO_MODELS=models):
            result=select_profile_orders(['1.01','2.02','1.07','2.03'],Transport(),set(models.values()))
        self.assertEqual(result['order'],['1.07','2.03','1.01','2.02'])
        self.assertEqual(result['source'],'llm_profiles')
        self.assertTrue(all(not row['authorizes_execution'] for row in result['profiles']))
