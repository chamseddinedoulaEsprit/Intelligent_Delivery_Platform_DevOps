import base64
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from cicd_critical_path.algorithm import InvalidWorkflow, MissingData, analyze_dag, parse_workflow, scenarios, duration_statistics
from cicd_critical_path.github import collect
from change_coverage.algorithm import added_lines, calculate_coverage, contiguous, read_changes
from change_coverage.reports import CoverageReport, read_coverage
from delivery_agents.operations import compute, critical
from analysis_services.explanations import finish, schema_for, template
from explainer_core.app_client import AppLLMClient, extract_object
from explainer_core.llm_client import FakeLLMClient, InvalidJSONError, TransportError


def jobs(edges, names):
    return {name: {'needs': sorted(a for a, b in edges if b == name), 'name': name, 'matrix': None} for name in names}


class DAGTests(unittest.TestCase):
    def test_eight_reference_graphs_and_import_parity(self):
        cases = [
            ('chain', jobs([('a','b'),('b','c')], 'abc'), {'a': 10, 'b': 20, 'c': 30}, 60, ['a','b','c']),
            ('diamond', jobs([('a','b'),('a','c'),('b','d'),('c','d')], 'abcd'), {'a':10,'b':20,'c':5,'d':4}, 34, ['a','b','d']),
            ('independent', jobs([], 'ab'), {'a':10,'b':20}, 20, ['b']),
            ('matrix_logical_max', jobs([], ['matrix']), {'matrix':30}, 30, ['matrix']),
            ('cycle', jobs([('a','b'),('b','a')], 'ab'), {'a':10,'b':20}, None, None),
            ('missing_dependency', jobs([('z','a')], 'a'), {'a':10}, None, None),
            ('equal', jobs([], 'ab'), {'a':10,'b':10}, 10, ['a']),
            ('single', jobs([], 'a'), {'a':7}, 7, ['a'])]
        for name, graph, durations, total, expected in cases:
            with self.subTest(name=name):
                if total is None:
                    with self.assertRaises(InvalidWorkflow): analyze_dag(graph, durations)
                    continue
                value = analyze_dag(graph, durations)
                self.assertAlmostEqual(value['total_s'], total)
                self.assertEqual(value['critical_path'], expected)
                legacy = critical({'pipeline_graph': {'nodes': {j:d/60 for j,d in durations.items()},
                                                     'edges': [(p,j) for j,b in graph.items() for p in b['needs']]}})
                self.assertAlmostEqual(value['total_s'], legacy['duration_min']*60)
                for job in graph:
                    self.assertAlmostEqual(value['slack'][job], legacy['slack_min'][job]*60)

    def test_parser_string_list_matrix_and_cycle(self):
        value = parse_workflow('jobs:\n  a:\n    runs-on: ubuntu-latest\n  b:\n    needs: a\n    strategy:\n      matrix:\n        python: ["3.10", "3.11"]\n')
        self.assertEqual(value['b']['needs'], ['a'])
        self.assertIsNotNone(value['b']['matrix'])
        with self.assertRaises((InvalidWorkflow, ValueError)):
            parse_workflow('jobs:\n  a: {needs: b}\n  b: {needs: a}')
        with self.assertRaises(InvalidWorkflow): parse_workflow('jobs:\n  a: {}\n  a: {}')

    def test_missing_duration_no_zero_imputation(self):
        with self.assertRaises(MissingData): analyze_dag(jobs([], 'a'), {})

    def test_what_if_recalculates_other_path(self):
        actions = scenarios(jobs([], 'ab'), {'a':100, 'b':95})
        reduce = next(a for a in actions if a['kind'] == 'reduce_duration')
        self.assertEqual(reduce['gain_s'], 5)
        self.assertEqual(reduce['action_id'], 'ACT-001')

    def test_medians_and_low_confidence(self):
        value = duration_statistics([1, 100, 3])
        self.assertEqual(value['duration_s'], 3)
        self.assertFalse(value['low_confidence'])
        self.assertTrue(duration_statistics([1, 3])['low_confidence'])

    def test_collection_matrix_uses_max_then_median(self):
        text = 'jobs:\n  test:\n    strategy:\n      matrix:\n        python: ["3.10", "3.11"]\n'
        class GitHubFake:
            def get(self, path): return {'encoding':'base64', 'content':base64.b64encode(text.encode()).decode()}
            def pages(self, path, key, limit=None):
                if key == 'workflow_runs':
                    return [{'id':i, 'head_sha': 'a'*40, 'conclusion':'success'} for i in range(1,4)]
                return [{'name':name, 'conclusion':'success', 'started_at':'2026-01-01T00:00:00Z',
                         'completed_at':end} for name,end in [('test (3.10)','2026-01-01T00:00:10Z'),('test (3.11)','2026-01-01T00:00:20Z')]]
        _, stats, provenance = collect('owner/repo', 'ci.yml', client=GitHubFake())
        self.assertEqual(stats['test']['duration_s'], 20)
        self.assertEqual(stats['test']['samples'], 3)
        self.assertEqual(len(provenance['sampled_runs']), 3)


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.source = 'def example():\n    x = 1\n    y = 2\n    return x + y\n'

    def calculate(self, changes, report, **kwargs):
        return calculate_coverage(changes, report, sources={'a.py':self.source}, **kwargs)

    def test_eight_coverage_cases(self):
        scenarios = [
            ('all_covered', {'a.py':[2]}, {'a.py':{'covered':[2], 'uncovered':[3,4]}}, 'covered'),
            ('one_gap', {'a.py':[2,3]}, {'a.py':{'covered':[2], 'uncovered':[3]}}, 'coverage_gaps'),
            ('file_missing', {'a.py':[2]}, {}, 'needs_data'),
            ('non_executable', {'a.py':[1]}, {'a.py':{'covered':[2], 'uncovered':[3]}}, 'covered'),
            ('contiguous', {'a.py':[2,3,4]}, {'a.py':{'covered':[], 'uncovered':[2,3,4]}}, 'coverage_gaps'),
            ('separate_blocks', {'a.py':[2,4]}, {'a.py':{'covered':[3], 'uncovered':[2,4]}}, 'coverage_gaps'),
            ('empty_diff', {}, {}, 'covered'),
            ('coverage_absent', {'a.py':[2]}, None, 'needs_data')]
        for name, changes, files, expected in scenarios:
            with self.subTest(name=name):
                report = CoverageReport(files) if files is not None else None
                value = self.calculate(changes, report)
                self.assertEqual(value['status'], expected)
                if name == 'contiguous': self.assertEqual(len(value['gaps']),1)
                if name == 'separate_blocks': self.assertEqual(len(value['gaps']),2)
                if name == 'one_gap':
                    self.assertEqual(value['changed_coverage_pct'],50)
                    self.assertEqual(value['gaps'][0]['enclosing_function'],'example')

    def test_existing_coverage_calculation_parity(self):
        report = CoverageReport({'a.py':{'covered':[2], 'uncovered':[3,4]}})
        value = self.calculate({'a.py':[2,3,4]}, report)
        legacy = compute('3.06', {'decision_at':datetime.now(timezone.utc).isoformat(), 'commit_id':'x',
                                  'coverage_commit_id':'x', 'changed_lines':{'a.py':[2,3,4]}, 'covered_lines':{'a.py':[2]}})
        self.assertEqual(value['status'],legacy['decision'])
        self.assertEqual(value['gaps'][0]['lines'],legacy['data']['uncovered_changed_lines']['a.py'])

    def test_revision_mismatch_and_source_absent(self):
        self.assertEqual(self.calculate({'a.py':[2]}, CoverageReport({'a.py':{'covered':[2],'uncovered':[]}}, 'old'), head='new')['status'],'needs_data')
        self.assertEqual(calculate_coverage({'a.py':[2]}, CoverageReport({'a.py':{'covered':[],'uncovered':[2]}}))['status'],'needs_data')

    def test_four_report_formats(self):
        cases = {
            'cov.json':json.dumps({'files':{'a.py':{'executed_lines':[2],'missing_lines':[3]}}}),
            'cob.xml':'<coverage><packages><package><classes><class filename="a.py"><lines><line number="2" hits="1"/><line number="3" hits="0"/></lines></class></classes></package></packages></coverage>',
            'jac.xml':'<report><package name=""><sourcefile name="a.py"><line nr="2" mi="0" ci="1"/><line nr="3" mi="1" ci="0"/></sourcefile></package></report>',
            'cov.info':'SF:a.py\nDA:2,1\nDA:3,0\nend_of_record\n'}
        for name, content in cases.items():
            with self.subTest(name=name):
                path = Path(self.tmp.name)/name
                path.write_text(content,encoding='utf-8')
                report = read_coverage(path)
                self.assertEqual(report.get_covered_lines('a.py'),{2})
                self.assertEqual(report.get_uncovered_lines('a.py'),{3})
                self.assertIsNone(report.get_covered_lines('missing.py'))

    def test_real_git_diff_excludes_test_file(self):
        repo = Path(self.tmp.name)
        def run(*args):
            return subprocess.run(['git',*args], cwd=repo, check=True, capture_output=True).stdout.decode().strip()
        run('init')
        (repo/'a.py').write_text('def example():\n    return 1\n',encoding='utf-8')
        run('add','a.py')
        run('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','base')
        base = run('rev-parse','HEAD')
        (repo/'a.py').write_text('def example():\n    return 2\n',encoding='utf-8')
        (repo/'test_a.py').write_text('assert True\n',encoding='utf-8')
        run('add','a.py','test_a.py')
        run('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','head')
        changes,sources,_,provenance = read_changes(repo,base,'HEAD')
        self.assertEqual(changes,{'a.py':[2]})
        self.assertIn('test_a.py',provenance['ignored_files'])
        self.assertIn('return 2',sources['a.py'])


class ServiceAndAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        patcher = patch('urllib.request.urlopen',side_effect=AssertionError('network forbidden'))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.facts = {**analyze_dag(jobs([], 'a'),{'a':120}), 'status':'ok',
                      'candidate_actions':[], 'low_confidence_jobs':[], 'evidence_ids':['DAG-001','JOB-a']}

    def test_fake_valid_invalid_reference_number_transport(self):
        good = template('4.09',self.facts)
        cases = [(good,'llm'), ('broken','template_fallback'),
                 ({**good,'bottlenecks':[{'job_id':'invented','why':'Unsupported','evidence_ids':['JOB-a']}]},'template_fallback'),
                 ({**good,'summary':'999 secondes.'},'template_fallback'), (TransportError('down'),'template_fallback')]
        for response, expected in cases:
            with self.subTest(expected=expected, response=str(response)):
                result = finish('4.09',self.facts,client=FakeLLMClient([response]*6),out=self.tmp.name)
                self.assertEqual(result['validation']['source'],expected)
                self.assertEqual(result['status'],'ok')

    def test_coverage_covered_never_calls_llm(self):
        facts = calculate_coverage({'a.py':[1]},CoverageReport({'a.py':{'covered':[1],'uncovered':[]}}))
        client = FakeLLMClient([])
        result = finish('3.06',facts,client=client,out=self.tmp.name,use_llm=False)
        self.assertFalse(client.calls)
        self.assertEqual(result['status'],'covered')

    def test_app_adapter_keeps_config_and_raw(self):
        raw = '```json\n' + json.dumps(template('4.09',self.facts)) + '\n```'
        class Transport:
            def chat(self,payload,timeout):
                self.payload,self.timeout = payload,timeout
                return {'message':{'content':raw},'done_reason':'stop'}
        transport = Transport()
        client = AppLLMClient('4.09',transport=transport,model='unchanged-app-model')
        client.complete('system','user',schema_for('4.09'))
        self.assertEqual(client.last_raw,raw)
        self.assertEqual(transport.payload['options'],{'temperature':0,'seed':42,'num_ctx':4096,'num_predict':320})
        self.assertEqual(transport.timeout,120)

    def test_extraction_does_not_repair_or_pick_nested_object(self):
        for raw in ['{"x": {"valid": true}', '{} {}', '{"x":1,"x":2}']:
            with self.subTest(raw=raw), self.assertRaises(InvalidJSONError): extract_object(raw)

    def test_rounded_minutes_provided_by_code(self):
        good = {**template('4.09',self.facts),'summary':'Durée calculée : 2 minutes.'}
        result = finish('4.09',self.facts,client=FakeLLMClient([good]),out=self.tmp.name)
        self.assertEqual(result['validation']['source'],'llm')

    def test_missing_report_public_contract(self):
        from change_coverage import analyze_change_coverage
        result = analyze_change_coverage('base','head',Path(self.tmp.name)/'missing.xml')
        self.assertEqual(result['status'],'needs_data')
        self.assertTrue({'status','facts','analysis','validation','evidence_ids'} <= result.keys())


if __name__ == '__main__': unittest.main()
