"""Synthetic contract fixtures; no learned labels, network or model execution."""
from copy import deepcopy
from datetime import timedelta
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase as UnitTestCase
from unittest.mock import patch
from django.core.exceptions import ValidationError
from django.http import Http404
from django.test import TestCase
from django.utils import timezone
from delivery.evidence_contracts import validate_data, ContractError, timestamp, CONTRACTS
from delivery.models import Artifact, WorkflowEvent, AnalysisRun, encoded
from delivery.services.provenance import envelope, inspect_artifact, inspect_evidence
from delivery.services.evidence import import_evidence, put, collect_finished, emit
from delivery.services.dispatch import capabilities, refresh_plan, assess, submit_analysis
from delivery.registry import SPECS
from delivery import tests as existing

SHA='a'*40
T='2026-10-01T10:00:00+00:00'
BEFORE='2026-10-01T09:00:00+00:00'
FUTURE='2026-10-01T11:00:00+00:00'


def reruns():
    return {'decision_at':T,'synthetic':True,'test_attempts':[
        dict(test_id='test_add',commit_id=SHA,environment_id='fixture-env',artifact_id='fixture-app',
            seed='42',order_id='fixed',attempt=n,execution_id='synthetic-'+str(n),
            outcome='fail' if n==2 else 'pass',available_at=BEFORE) for n in (1,2,3)]}


class SchemaTests(UnitTestCase):
    def rejects(self,kind,data,code):
        with self.assertRaises(ContractError) as caught: validate_data(kind,data,SHA)
        self.assertEqual(caught.exception.code,code)

    def test_three_comparable_distinct_reruns(self): validate_data('TEST_EXECUTIONS',reruns(),SHA)

    def test_reruns_different_commit_refused(self):
        p=reruns();p['test_attempts'][1]['commit_id']='b'*40
        self.rejects('TEST_EXECUTIONS',p,'WRONG_COMMIT')

    def test_reruns_different_conditions_refused(self):
        p=reruns();p['test_attempts'][1]['seed']='43'
        self.rejects('TEST_EXECUTIONS',p,'RERUNS_NOT_COMPARABLE')

    def test_duplicate_rerun_not_three_executions(self):
        p=reruns();p['test_attempts'][1]=deepcopy(p['test_attempts'][0])
        self.rejects('TEST_EXECUTIONS',p,'RERUNS_NOT_COMPARABLE')

    def test_two_reruns_refused(self):
        p=reruns();p['test_attempts'].pop()
        self.rejects('TEST_EXECUTIONS',p,'RERUNS_NOT_COMPARABLE')

    def test_future_rerun_refused(self):
        p=reruns();p['test_attempts'][0]['available_at']=FUTURE
        self.rejects('TEST_EXECUTIONS',p,'TEMPORAL_INVALID')

    def test_coverage_other_commit(self):
        self.rejects('COVERAGE_REPORT',{'commit_sha':'b'*40,'format':'lcov','files':[]},'WRONG_COMMIT')

    def test_coverage_subset_and_relative_paths(self):
        p={'commit_sha':SHA,'format':'coverage.py','files':[{'path':'app.py','executable_lines':[1,2],'covered_lines':[1]}]}
        validate_data('COVERAGE_REPORT',p,SHA)
        for invalid in ({'path':'../app.py','executable_lines':[1],'covered_lines':[1]},
                        {'path':'app.py','executable_lines':[1],'covered_lines':[2]}):
            p['files']=[invalid];self.rejects('COVERAGE_REPORT',p,'INVALID')

    def test_resolved_dependencies(self):
        validate_data('DEPENDENCY_MANIFEST',{'manifest_type':'requirements.txt','manifest_text':'demo-package==1.2.3'},SHA)

    def test_unresolved_dependencies(self):
        for text in ('demo-package>=1','demo-package==1.*','demo-package'):
            self.rejects('DEPENDENCY_MANIFEST',{'manifest_type':'requirements.txt','manifest_text':text},'DEPENDENCIES_UNRESOLVED')

    def test_missing_pipeline_states(self):
        self.rejects('PIPELINE_STATES',{'pipeline_graph':{'nodes':{'build':{}},'edges':[],'source':'build'},'decision_at':T},'STATES_MISSING')

    def test_state_graph_actual_backend_shape(self):
        p={'pipeline_graph':{'nodes':{'build':{'state':'failed','available_at':BEFORE},'test':{'state':'blocked','available_at':BEFORE}},
                            'edges':[{'from':'build','to':'test','kind':'hard'}],'source':'build'},'decision_at':T}
        validate_data('PIPELINE_STATES',p,SHA)
        p['pipeline_graph']['edges'].append({'from':'test','to':'build','kind':'hard'})
        self.rejects('PIPELINE_STATES',p,'STATES_MISSING')

    def test_history_strictly_before_prediction(self):
        p={'additions':1,'deletions':0,'previous_runs':1,'previous_failures':1,'decision_at':T,
           'history':[{'id':'earlier','status':'FAILED','finished_at':BEFORE,'available_at':BEFORE}]}
        validate_data('GIT_DIFF_STATS',p,SHA)
        for stamp in (T,FUTURE):
            p['history'][0]['available_at']=stamp
            self.rejects('GIT_DIFF_STATS',p,'TEMPORAL_INVALID')

    def test_history_counts_cannot_be_invented(self):
        self.rejects('GIT_DIFF_STATS',{'additions':1,'deletions':0,'previous_runs':3,'previous_failures':1,'history':[],'decision_at':T},'INVALID')

    def test_naive_timestamp_refused(self):
        with self.assertRaises(ContractError): timestamp('2026-10-01T12:00:00')

    def test_oversized_json(self):
        self.rejects('WORKFLOW_DEFINITION',{'workflow_yaml':'x'*196609},'SIZE_LIMIT')

    def test_wrong_json_type(self):
        self.rejects('WORKFLOW_DEFINITION',{'workflow_yaml':[]},'INVALID')

    def test_no_zero_replacement_for_absent_duration(self):
        self.rejects('JOB_TIMINGS',{'metadata':{'commit_sha':SHA,'low_confidence':True},
            'duration_statistics':{'build':{'duration_s':None,'samples':1}}},'INVALID')

    def test_negative_or_boolean_stats_refused(self):
        for value in (-1,True):
            self.rejects('GIT_DIFF_STATS',{'additions':value,'deletions':0,'previous_runs':0,'previous_failures':0,'history':[],'decision_at':T},'INVALID')


class EvidenceIntegrationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.fixture=TemporaryDirectory();cls.addClassCleanup(cls.fixture.cleanup)
        cls.fixture_path=Path(cls.fixture.name)/'source'
        cls.shas=existing.build_fixture(cls.fixture_path)
    setUpTestData=classmethod(existing.WorkspaceTests.setUpTestData.__func__)
    setUp=existing.WorkspaceTests.setUp
    new=existing.WorkspaceTests.new
    finish=existing.WorkspaceTests.finish
    ready=existing.WorkspaceTests.ready
    authorize=existing.WorkspaceTests.authorize

    def prepared(self):
        run=self.new();return run,run.evidence.get(kind='GIT_DIFF_STATS')

    def mutate(self,item,fn):
        item.payload=deepcopy(item.payload);fn(item.payload)
        item.sha256=hashlib.sha256(encoded(item.payload)).hexdigest()
        return item

    def codes(self,item,run,**kwargs):
        return [r['code'] for r in inspect_artifact(item,run,**kwargs)['reasons']]

    def test_correct_context_hash_accepted(self):
        run,a=self.prepared()
        self.assertTrue(inspect_artifact(a,run,analyzer='1.02')['admissible'])
        self.assertIn('SIMULATION_NOT_PRODUCTION',inspect_artifact(a,run)['warnings'])

    def test_wrong_commit_refused_even_with_valid_hash(self):
        run,a=self.prepared();self.mutate(a,lambda p:p['_evidence']['context'].update(commit_sha='b'*40))
        self.assertIn('WRONG_COMMIT',self.codes(a,run))

    def test_wrong_repository_refused(self):
        run,a=self.prepared();self.mutate(a,lambda p:p['_evidence']['context'].update(repository_id='other'))
        self.assertIn('WRONG_REPOSITORY',self.codes(a,run))

    def test_wrong_pipeline_refused(self):
        run,a=self.prepared();other=self.new()
        self.assertIn('WRONG_PIPELINE',self.codes(a,other))

    def test_wrong_job_and_attempt_refused(self):
        run=self.finish();a=run.evidence.filter(kind='JOB_LOG').first()
        other=next(j for j in run.jobs.all() if j.pk!=a.job_id)
        self.assertIn('WRONG_JOB',self.codes(a,run,expected_job=other))
        self.mutate(a,lambda p:p['_evidence']['context'].update(attempt=2))
        self.assertIn('WRONG_ATTEMPT',self.codes(a,run,expected_job=a.job))

    def test_other_user_and_other_pipeline_inaccessible(self):
        run,a=self.prepared()
        with self.assertRaises(Http404): inspect_evidence(self.bob,run.pk,a.pk)
        with self.assertRaises(Http404): inspect_evidence(self.alice,self.new().pk,a.pk)
        with self.assertRaises(Http404): capabilities(self.bob,run.pk)

    def test_bad_hash_refused(self):
        run,a=self.prepared();a.sha256='0'*64
        self.assertIn('HASH_MISMATCH',self.codes(a,run))

    def test_unknown_schema_refused_but_still_consultable(self):
        run,a=self.prepared();self.mutate(a,lambda p:p['_evidence'].update(schema_version=999))
        self.assertIn('SCHEMA_UNSUPPORTED',self.codes(a,run))
        # A foreign schema can be retained as a user import, without normalization.
        p=deepcopy(a.payload);observed=timezone.now()
        p['_evidence']['context']['job_id']=None
        imported=import_evidence(self.alice,run.pk,kind=a.kind,payload=p,observed_at=observed)
        self.assertFalse(inspect_artifact(imported,run)['admissible'])
        self.assertEqual(self.client.get(f'/workspace/evidence/{imported.pk}/').status_code,200)

    def test_expiration_and_temporal_incoherence(self):
        run,a=self.prepared()
        self.mutate(a,lambda p:p['_evidence'].update(expires_at='2000-01-01T00:00:00+00:00'))
        self.assertIn('EXPIRED',self.codes(a,run))
        a.refresh_from_db()
        self.mutate(a,lambda p:p['_evidence'].update(collected_at='2100-01-01T00:00:00+00:00'))
        self.assertIn('TEMPORAL_INVALID',self.codes(a,run))

    def test_no_silent_origin_upgrade(self):
        run,a=self.prepared();self.mutate(a,lambda p:p['_evidence'].update(original_origin='OBSERVED'))
        self.assertIn('ORIGIN_MISMATCH',self.codes(a,run))
        a.refresh_from_db();self.assertEqual(a.origin,'MEASURED_SIMULATION')

    def test_legacy_import_stays_readable_but_not_admissible(self):
        run=self.new();p={'observations':[{'id':'one','statement':'Synthetic fixture'}],'decision_at':timezone.now().isoformat()}
        a=import_evidence(self.alice,run.pk,kind='OBSERVATIONS',payload=p,observed_at=timezone.now(),synthetic=True)
        old=a.sha256
        self.assertIn('LEGACY_UNDOCUMENTED',self.codes(a,run))
        self.assertEqual(self.client.get(f'/workspace/evidence/{a.pk}/').status_code,200)
        a.refresh_from_db();self.assertEqual(a.origin,'SYNTHETIC_TEST');self.assertEqual(a.sha256,old)

    def test_legacy_job_log_corroborated_without_rewrite(self):
        run=self.finish();a=run.evidence.filter(kind='JOB_LOG').first()
        self.mutate(a,lambda p:p.pop('_evidence'))
        r=inspect_artifact(a,run,expected_job=a.job)
        self.assertTrue(r['admissible']);self.assertEqual(r['schema_version'],0)
        self.assertNotIn('_evidence',a.payload)
        self.mutate(a,lambda p:p.update(log='invented log'))
        self.assertIn('PROVENANCE_INSUFFICIENT',self.codes(a,run,expected_job=a.job))

    def test_identical_import_idempotent_and_event_once(self):
        run=self.new();p={'opaque':'synthetic fixture'};t=timezone.now()
        a=import_evidence(self.alice,run.pk,kind='OBSERVATIONS',payload=p,observed_at=t,synthetic=True)
        b=import_evidence(self.alice,run.pk,kind='OBSERVATIONS',payload=p,observed_at=t,synthetic=True)
        self.assertEqual(a.pk,b.pk)
        self.assertEqual(WorkflowEvent.objects.filter(pipeline=run,event_key='evidence:'+str(a.pk)).count(),1)

    def test_versioned_wrong_commit_import_refused(self):
        run=self.new();t=timezone.now()
        p=envelope(run,'COVERAGE_REPORT',{'commit_sha':'b'*40,'format':'lcov','files':[]},
            origin='USER_IMPORT',producer='django_user:'+str(self.alice.pk),observed_at=t)
        with self.assertRaises(ValidationError): import_evidence(self.alice,run.pk,kind='COVERAGE_REPORT',payload=p,observed_at=t)

    def test_predicted_history_invented_run_refused(self):
        run,a=self.prepared()
        def edit(p):
            t=(run.created_at-timedelta(days=1)).isoformat()
            p.update(previous_runs=1,previous_failures=1,history=[{'id':'00000000-0000-0000-0000-000000000001','status':'FAILED','finished_at':t,'available_at':t}])
        self.mutate(a,edit)
        self.assertIn('PROVENANCE_INSUFFICIENT',self.codes(a,run,analyzer='1.02'))

    def test_capability_and_event_reasons_distinct(self):
        run=self.finish();event=run.events.get(kind='tests_completed')
        _,_,reasons,_=assess(event,SPECS['3.06'])
        self.assertIn('CAPABILITY_UNAVAILABLE',[r['code'] for r in reasons])
        self.assertIn('MISSING',[r['code'] for r in reasons])
        _,_,reasons,_=assess(event,SPECS['1.01'])
        self.assertEqual(reasons[0]['code'],'EVENT_NOT_RELEVANT')

    def test_supervisor_query_is_read_only_no_model_or_backend(self):
        run=self.new();counts=(Artifact.objects.count(),WorkflowEvent.objects.count(),AnalysisRun.objects.count())
        with patch('console.services.Backend.catalog') as cat,patch('console.services.Backend.submit') as post:
            first=capabilities(self.alice,run.pk);second=capabilities(self.alice,run.pk)
        self.assertEqual(first,second);cat.assert_not_called();post.assert_not_called()
        self.assertEqual(counts,(Artifact.objects.count(),WorkflowEvent.objects.count(),AnalysisRun.objects.count()))
        self.assertTrue(all(not r['authorizes_execution'] for r in first))

    def test_metadata_never_sent_to_backend(self):
        row=self.ready();session=self.authorize()
        with patch('console.services.Backend.catalog',return_value=[]): submit_analysis(self.alice,session,row.pk)
        row.refresh_from_db()
        self.assertIn('_evidence_report',row.input_snapshot)
        self.assertNotIn('_evidence_report',row.backend_run.inputs['1.01'])
        self.assertNotIn('_evidence',row.backend_run.inputs['1.01'])

    def test_invalid_newest_proof_not_replaced_by_older_valid(self):
        run=self.new();t=timezone.now()
        p={'expected_config':{'pool':1},'reference_version':'fixture'}
        valid=envelope(run,'EXPECTED_CONFIG',p,origin='USER_IMPORT',producer='django_user:'+str(self.alice.pk),observed_at=t)
        import_evidence(self.alice,run.pk,kind='EXPECTED_CONFIG',payload=valid,observed_at=t)
        import_evidence(self.alice,run.pk,kind='EXPECTED_CONFIG',payload={'broken':True},observed_at=timezone.now())
        e=emit(run,'release_requested','test-release')
        _,_,reasons,_=assess(e,SPECS['3.04'])
        self.assertIn('LEGACY_UNDOCUMENTED',[r['code'] for r in reasons])

    def test_secrets_not_echoed_in_reports(self):
        run,a=self.prepared()
        a.payload={'token':'do-not-echo-this-synthetic-token'}
        r=inspect_artifact(a,run)
        self.assertFalse(r['admissible']);self.assertNotIn('do-not-echo',json.dumps(r))

    def test_no_explicit_job_unscoped_fallback(self):
        run=self.finish();event=run.events.get(kind='job_failed')
        t=timezone.now();p={'observations':[{'id':'x','statement':'Synthetic','available_at':t.isoformat()}],'decision_at':t.isoformat()}
        a=import_evidence(self.alice,run.pk,kind='OBSERVATIONS',payload=p,observed_at=t)
        self.assertIn('WRONG_JOB',self.codes(a,run,expected_job=event.job))
