"""LLM policy tests use existing FakeLLMClient; no inference metrics claimed."""
from unittest import TestCase
from explainer_core.llm_client import FakeLLMClient, TransportError
from supervisor.advisor import select_order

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
