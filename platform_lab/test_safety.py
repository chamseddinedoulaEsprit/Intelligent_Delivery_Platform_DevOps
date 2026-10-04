import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from .llm import diagnose,validate_final,explain
from .tools import execute,example
from .store import clean
from .api import Runtime
from .contracts import ContractError
from .scanners import trivy_report,checkov_report,compose_scan

class FakeClient:
    def __init__(self,fault=None):self.fault=fault
    def request(self,path,*args,**kwargs):return {'models':[{'name':'llama3.1:8b','digest':'fake-test-only'}]}
    def chat(self,payload,timeout):
        if 'tools' in payload:
            return {'message':{'role':'assistant','tool_calls':[{'function':{'name':'shell','arguments':{}}}]}}
        reference=re.search(r'E[0-9a-f]{12}',json.dumps(payload['messages'])).group()
        data={'category':'unknown','evidence_ids':[reference],'summary':'Insufficient discriminating observations',
            'missing_information':['Correlated runtime evidence'],'next_check':'Inspect correlated observations'}
        if self.fault=='reference':data['evidence_ids']=['E000000000000']
        return {'message':{'content':json.dumps(data)},'done_reason':'length' if self.fault=='truncated' else 'stop'}

class LLMSafety(unittest.TestCase):
    def test_specialist_labels_constrained_before_generation(self):
        from .explanation import explain as constrained
        class Client(FakeClient):
            def chat(self,payload,timeout):
                self.payload=payload
                evidence=json.loads(payload['messages'][1]['content'])
                return {'message':{'content':json.dumps({'decision':'localized','evidence_id':evidence['evidence_id'],
                    'summary':'Emplacement proposé, cause non confirmée.','next_check':'Vérifier le composant.'})},'done_reason':'stop'}
        c=Client();r=constrained('2.03',execute('2.03',example('2.03')),client=c)
        self.assertEqual(r['status'],'validated');self.assertEqual(r['execution_kind'],'simulated_client')
        self.assertEqual(c.payload['format']['properties']['decision']['enum'],['needs_data','localized','unknown'])
    def view(self,tmp):
        p=Path(tmp);(p/'initial.json').write_text(json.dumps({'run_id':'unit','decision_at':'2026-10-03T12:00:00Z','application_status':'unknown'}))
        return p
    def test_references_truncation_and_forbidden_tool_not_repaired(self):
        with tempfile.TemporaryDirectory() as tmp:
            view=self.view(tmp)
            self.assertEqual(diagnose(view,'fixed',client=FakeClient())['status'],'validated')
            wrong=diagnose(view,'fixed',client=FakeClient('reference'))
            self.assertEqual(wrong['status'],'invalid');self.assertEqual(wrong['output']['evidence_ids'],['E000000000000'])
            self.assertEqual(diagnose(view,'fixed',client=FakeClient('truncated'))['status'],'blocked')
            forbidden=diagnose(view,'adaptive',client=FakeClient())
            self.assertEqual(forbidden['status'],'blocked');self.assertIn('allowlist',forbidden['errors'][0])
    def test_unavailable_model_preserves_computation(self):
        client=FakeClient();client.request=lambda *a,**k:{'models':[]}
        calculation=execute('1.01',example('1.01'))
        self.assertEqual(explain('1.01',calculation,client=client)['status'],'blocked')
        self.assertEqual(calculation['computed']['decision'],'configuration')
    def test_unknown_requires_missing_evidence(self):
        value={'category':'unknown','evidence_ids':['E123456789abc'],'summary':'Unknown','missing_information':[],'next_check':'Inspect'}
        self.assertTrue(validate_final(value,{'E123456789abc':{}}))

class DataSafety(unittest.TestCase):
    def test_opaque_configuration_dates_not_normalized(self):
        p=example('3.04');p['expected_config']={'deadline':'free-form setting'};p['observed_config']=p['expected_config']
        self.assertEqual(execute('3.04',p)['computed']['data']['diff'],[])
    def test_nested_json_secrets_and_no_silent_input_change(self):
        self.assertNotIn('sensitive-value',clean({'stdout':'{"POSTGRES_PASSWORD":"sensitive-value"}'})['stdout'])
        with tempfile.TemporaryDirectory() as tmp:
            runtime=Runtime(tmp)
            try:
                p=example('3.04');p['expected_config']={'password':'one'};p['observed_config']={'password':'two'}
                with self.assertRaises(ContractError):runtime.submit('owner',{'id':'3.04','data':p})
            finally:runtime.queue.put(None);runtime.worker.join(5);runtime.instance_lock.close()
    def test_scanner_import_does_not_claim_execution(self):
        value={'SchemaVersion':2,'Metadata':{'ImageConfig':{}},'Results':[{'Target':'image','Vulnerabilities':[{'VulnerabilityID':'CVE-fixture','PkgName':'fixture','Severity':'HIGH'}]}]}
        report=trivy_report(value,artifact='fixture',available_at='2026-10-03T12:00:00Z',database_as_of='2026-10-03T10:00:00Z')
        self.assertFalse(report['complete']);self.assertEqual(len(report['findings']),1)
        self.assertFalse(checkov_report({'results':{'failed_checks':[],'parsing_errors':['unparsed']}})['complete'])
        self.assertTrue(compose_scan({'services':{'x':{'image':'fixture','privileged':True}}})['findings'])

if __name__=='__main__':unittest.main()
