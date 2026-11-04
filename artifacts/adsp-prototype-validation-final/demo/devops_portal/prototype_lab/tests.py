import json,uuid,tempfile
from pathlib import Path
from unittest.mock import patch
from django.test import TestCase,Client,override_settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied
from .catalog import IDEAS,profiles,selected_registry
from .models import PrototypeRun
from .services import run_fixture,digest
from .adapters import fixture,execute,verify,partial,choices

class LabTests(TestCase):
    def setUp(self):
        self.a=get_user_model().objects.create_user(username='lab-a',password='test-password')
        self.b=get_user_model().objects.create_user(username='lab-b',password='test-password')
        self.a.user_permissions.add(Permission.objects.get(codename='run_fixture'))
        self.client.force_login(self.a)
    def test_exact_selected_ids(self):
        self.assertEqual(set(IDEAS),set('1.01 1.02 1.04 1.07 2.01 2.02 2.03 2.08 3.03 3.04 3.05 3.06 4.02 4.03 4.04 4.09'.split()))
        self.assertEqual(len(selected_registry()),16)
    def test_existing_registry_preserved(self):
        from delivery.registry import SPECS
        self.assertTrue(all(k in SPECS for k in ('1.07','3.05','3.06','4.09')))
    def test_profiles_four_models_four_roles(self):
        p=profiles();self.assertEqual(len(p),4);self.assertEqual(len({x['model'] for x in p.values()}),4)
        self.assertEqual(p['developer']['capabilities'],['1.01','1.02','1.04','1.07'])
        self.assertEqual(p['security']['capabilities'],['3.03','3.04','3.05','3.06'])
    def test_anonymous_denied(self):self.assertEqual(Client().get('/validation/').status_code,302)
    def test_dashboard_read_only(self):
        with patch('prototype_lab.services.run_trusted') as p:
            self.assertEqual(self.client.get('/validation/').status_code,200);p.assert_not_called()
        self.assertEqual(PrototypeRun.objects.count(),0)
    def test_details_six_requirements(self):
        r=self.client.get('/validation/idea/3.06/')
        for s in ('LLM used','Memory','Actions','Tools','Agent pipeline','AI techniques','Changed-Line Coverage Gaps'):self.assertContains(r,s)
    def test_replaced_idea_not_in_current_lab(self):self.assertEqual(self.client.get('/validation/idea/3.02/').status_code,404)
    def test_no_permission_refused(self):
        with self.assertRaises(PermissionDenied):run_fixture(self.b,'3.05','primary',uuid.uuid4())
    def test_csrf_enforced(self):
        c=Client(enforce_csrf_checks=True);c.force_login(self.a)
        self.assertEqual(c.post('/validation/idea/3.05/run/',{'request_key':str(uuid.uuid4())}).status_code,403)
    def test_ordinary_get_never_runs(self):self.assertEqual(self.client.get('/validation/idea/3.05/run/').status_code,405)
    def test_unknown_command_rejected(self):
        for x in ('3.05;whoami','../3.05','3.01'):
            with self.assertRaises(ValueError):run_fixture(self.a,x,'primary',uuid.uuid4())
    @override_settings(VALIDATION_LAB_ISOLATED=False)
    def test_main_portal_cannot_enable_helper(self):
        with self.assertRaises(PermissionDenied):run_fixture(self.a,'3.05','primary',uuid.uuid4())
    def test_result_and_replay(self):
        key=uuid.uuid4();r=run_fixture(self.a,'3.05','primary',key)
        self.assertEqual(r.state,'COMPLETED');self.assertEqual(r.result_sha256,digest(r.result))
        with patch('prototype_lab.services.run_trusted') as p:
            self.assertEqual(run_fixture(self.a,'3.05','primary',key).pk,r.pk);p.assert_not_called()
        with self.assertRaises(ValueError):run_fixture(self.a,'3.06','primary',key)
    def test_other_owner_cannot_read(self):
        r=run_fixture(self.a,'3.05','primary',uuid.uuid4());self.client.force_login(self.b)
        self.assertEqual(self.client.get('/validation/trace/'+str(r.pk)+'/').status_code,404)
        self.assertNotContains(self.client.get('/validation/memory/'),str(r.pk))
    def test_memory_retrieval_owner_scoped(self):
        first=run_fixture(self.a,'3.05','primary',uuid.uuid4());second=run_fixture(self.a,'3.05','primary',uuid.uuid4())
        self.assertIn(str(first.pk),second.trace[2]['references'])
    def test_missing_input_blocked(self):
        r=run_fixture(self.a,'3.05','missing',uuid.uuid4());self.assertEqual(r.state,'WAITING_DATA')
    def test_process_timeout_visible(self):
        proc={'status':'TIMED_OUT','duration_ms':10000,'stdout':'','stderr':'','output_truncated':False,'error_summary':'process_timeout'}
        with patch('prototype_lab.services.run_trusted',return_value=proc):r=run_fixture(self.a,'3.05','primary',uuid.uuid4())
        self.assertEqual(r.state,'TIMED_OUT');self.assertFalse(r.result['authorizes_execution'])
    def test_invalid_output_rejected(self):
        proc={'status':'SUCCEEDED','duration_ms':1,'stdout':'not JSON','stderr':'','output_truncated':False,'error_summary':''}
        with patch('prototype_lab.services.run_trusted',return_value=proc):r=run_fixture(self.a,'3.05','primary',uuid.uuid4())
        self.assertEqual(r.state,'FAILED')
    def test_replacement_engines_do_not_submit_or_train(self):
        with patch('console.services.Backend.submit',side_effect=AssertionError),patch('delivery_agents.operations.supervised',side_effect=AssertionError):
            for k in ('1.07','3.05','3.06','4.09'):
                r=execute(k,fixture(k),Path(tempfile.gettempdir()));self.assertNotIn(r['status'],('error','needs_data'));self.assertFalse(r['authorizes_execution'])
    def test_invalid_coverage_lines_refused(self):
        d=fixture('3.06');d['changed_lines']['demo/app.py']=[0]
        with self.assertRaises(ValueError):execute('3.06',d,Path('.'))
    def test_unknown_quote_refused(self):
        self.assertFalse(verify('1.01',{'log':'observed'}, {'authorizes_execution':False,'analysis':{'start_line':1,'end_line':1,'excerpt':'invented'}}))
    def test_model_page_does_not_infer(self):
        with patch('prototype_lab.views.probe') as p:self.assertEqual(self.client.get('/validation/models/').status_code,200);p.assert_not_called()
    def test_pages_work(self):
        for path in ('real','models','memory','architecture'):self.assertEqual(self.client.get('/validation/'+path+'/').status_code,200)
    def test_partial_does_not_promote_missing_probability(self):
        r=execute('2.01',fixture('2.01'),Path(tempfile.gettempdir())/'adsp-policy-test')
        self.assertTrue(partial('2.01',r));self.assertFalse(verify('2.01',fixture('2.01'),r))
        self.assertIsNone(r['facts']['probability_of_failure'])
    def test_drift_boolean_mapping_passes_existing_guard(self):
        from supervisor.tools import bounded
        r=execute('3.04',fixture('3.04'),Path(tempfile.gettempdir())/'adsp-drift-test')
        bounded(r);self.assertFalse(r['facts']['change_approval_known'])

    def test_llm_explanation_accepted_and_result_unchanged(self):
        r=run_fixture(self.a,'3.05','primary',uuid.uuid4());before=r.result_sha256
        fake=type('C',(),{'chat':lambda s,b,t:{'message':{'content':json.dumps({'explanation':'Le moteur signale une règle SSH publique ; une revue humaine est nécessaire.'})}}})()
        with patch('prototype_lab.views.generate_explanation',wraps=lambda *a,**k:__import__('prototype_lab.llm_probe',fromlist=['x']).generate_explanation(*a,client=fake)):
            self.client.post('/validation/trace/'+str(r.pk)+'/explain/')
        r.refresh_from_db();step=r.trace[-1]
        self.assertEqual((step['stage'],step['status']),('LLM EXPLANATION','SUCCEEDED'));self.assertEqual(r.result_sha256,before)
    def test_llm_invented_number_refused(self):
        from .llm_probe import generate_explanation
        fake=type('C',(),{'chat':lambda s,b,t:{'message':{'content':json.dumps({'explanation':'Il y a exactement 987654 vulnérabilités confirmées dans ce dépôt.'})}}})()
        out=generate_explanation('3.05','x','COMPLETED',{'decision':'ok'},client=fake)
        # The invented text never reaches the user: a deterministic explanation replaces it.
        self.assertEqual((out['status'],out['evaluation']),('DETERMINISTIC','BLOCKED_AFTER_REVISION'))
        self.assertNotIn('987654',out['detail'])

    def test_one_revision_then_accepted(self):
        from .llm_probe import generate_explanation
        answers=iter(['Il y a 987654 incidents.','Le moteur signale une règle SSH publique ; revue humaine nécessaire.'])
        calls=[]
        def chat(s,b,t):
            calls.append(b);return {'message':{'content':json.dumps({'explanation':next(answers)})}}
        out=generate_explanation('3.05','x','COMPLETED',{'decision':'misconfiguration'},client=type('C',(),{'chat':chat})())
        self.assertEqual((out['status'],out['evaluation']),('SUCCEEDED','ACCEPTED_AFTER_REVISION'))
        self.assertEqual(len(calls),2);self.assertIn('invented_numbers',calls[1]['messages'][-1]['content'])
    def test_second_failure_blocks_without_loop(self):
        from .llm_probe import generate_explanation
        calls=[]
        def chat(s,b,t):
            calls.append(1);return {'message':{'content':json.dumps({'explanation':'The root cause is the cache, guaranteed.'})}}
        out=generate_explanation('3.05','x','COMPLETED',{'decision':'misconfiguration'},client=type('C',(),{'chat':chat})())
        self.assertEqual((out['status'],out['evaluation']),('DETERMINISTIC','BLOCKED_AFTER_REVISION'));self.assertEqual(len(calls),2)
        self.assertNotIn('root cause',out['detail'].lower())
    def test_model_unavailable_is_safe_fallback(self):
        from .llm_probe import generate_explanation
        def chat(s,b,t):raise ConnectionError('down')
        out=generate_explanation('3.05','x','COMPLETED',{'decision':'misconfiguration'},client=type('C',(),{'chat':chat})())
        self.assertEqual(out['evaluation'],'MODEL_UNAVAILABLE_OR_INVALID');self.assertFalse(out['authorizes_execution'])
        self.assertEqual(out['status'],'DETERMINISTIC');self.assertIn('misconfiguration',out['detail'])
    def test_deterministic_fallback_is_faithful_for_every_fixture(self):
        # The fallback must pass the same guardrails it replaces, on every real engine result of the lab.
        from .llm_probe import deterministic_explanation
        from .catalog import IDEAS
        from supervisor.guardrails import check_text
        for idea in IDEAS:
            for key,_,data,_ in choices(idea):
                result=execute(idea,data,Path(tempfile.mkdtemp()))
                text=deterministic_explanation(IDEAS[idea],'COMPLETED',result)
                facts=json.dumps({'facts':result.get('facts',result.get('data',{})),'decision':result.get('decision') or result.get('status'),
                    'limitation':IDEAS[idea]['limitation'],'idea':idea},ensure_ascii=False)
                with self.subTest(idea=idea,scenario=key):
                    self.assertEqual(check_text(text,facts,structured=result),[],text)

def missing_case(idea):
    def test(self):
        r=execute(idea,fixture(idea,'missing'),Path('.'))
        self.assertEqual(r['status'],'needs_data');self.assertFalse(r['authorizes_execution'])
    return test
for _id in IDEAS:setattr(LabTests,'test_missing_'+_id.replace('.','_'),missing_case(_id))
