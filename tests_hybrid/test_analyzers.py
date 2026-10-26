"""Offline UNIT fixtures; no training/evaluation corpus constructed."""
import base64
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from explainer_core.llm_client import FakeLLMClient
from cicd_critical_path.github import GitHubClient, collect
from hybrid_analyzers.service import analyze
from hybrid_analyzers.critical_path import CriticalPathAnalyzer
from hybrid_analyzers.coverage import ChangeCoverageAnalyzer
from hybrid_analyzers.failure_excerpt import FailureExcerptAnalyzer
from hybrid_analyzers.flaky_test import FlakyTestAnalyzer
# Reuse the existing eight-graph/eight-coverage reference suites and parity tests.
from tests_explainers.test_algorithms import DAGTests, CoverageTests


def reruns(count=3, mixed=True):
    return {'decision_at': '2026-01-02T00:00:00Z', 'synthetic': True,
            'test_attempts': [{'id': 'fixture-' + str(i), 'test_id': 'unit-test',
                              'commit_id': 'fixture-commit', 'environment_id': 'fixture-env',
                              'artifact_id': 'fixture-artifact', 'seed': 42, 'order_id': 'fixed',
                              'available_at': '2026-01-01T00:00:00Z',
                              'outcome': 'fail' if i == 1 and mixed else 'pass',
                              'log': 'timeout while connecting' if i == 1 else 'passed'} for i in range(count)]}


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        for target in ('requests.sessions.Session.request', 'cicd_critical_path.github.urlopen'):
            patcher = patch(target, side_effect=AssertionError('network forbidden'))
            patcher.start(); self.addCleanup(patcher.stop)

    def run_case(self, aid, inputs, response=None):
        return analyze(aid, inputs, client=FakeLLMClient([response] * 2) if response is not None else None,
                       use_llm=response is not None, out=self.tmp.name)

    def critical(self):
        return {'workflow_yaml': 'jobs:\n  a: {}\n  b: {needs: a}\n',
                'duration_statistics': {j: {'duration_s': value, 'min_s': value, 'max_s': value,
                                           'stddev_s': 0, 'samples': 2} for j, value in [('a', 10), ('b', 20)]}}

    def test_critical_template_low_confidence_and_missing(self):
        result = self.run_case('4.09', self.critical())
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(result['facts']['total_s'], 30)
        self.assertEqual(result['validation']['source'], 'rules')
        self.assertTrue(result['facts']['low_confidence'])
        self.assertEqual(self.run_case('4.09', {})['status'], 'needs_data')

    def test_critical_unknown_action_and_low_confidence_caveat_rejected(self):
        analyzer = CriticalPathAnalyzer()
        facts = analyzer.compute_facts(analyzer.collect(self.critical()))
        good = analyzer.template(facts)
        good['recommendations'] = [{'action_id': 'ACT-999', 'rationale': 'hypothèse',
                                    'risk': 'high', 'evidence_ids': ['DAG-001']}]
        self.assertEqual(self.run_case('4.09', self.critical(), good)['validation']['source'], 'template_fallback')
        good = analyzer.template(facts); good['caveats'] = []
        self.assertEqual(self.run_case('4.09', self.critical(), good)['validation']['source'], 'template_fallback')

    def test_invalid_workflow_status(self):
        inputs = self.critical(); inputs['workflow_yaml'] = 'jobs:\n  a: {needs: b}\n  b: {needs: a}\n'
        result = self.run_case('4.09', inputs)
        self.assertEqual(result['status'], 'error')
        self.assertEqual(result['facts']['reason'], 'invalid_workflow')

    def test_flaky_mixed_stable_missing_and_controls(self):
        result = self.run_case('1.04', reruns())
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(result['facts']['observed_status'], 'flaky_observed')
        self.assertEqual(result['facts']['groups'][0]['attempts'], 3)
        self.assertEqual(result['facts']['legacy_decision'], 'suspected_flaky')
        self.assertEqual(self.run_case('1.04', reruns(mixed=False))['facts']['observed_status'], 'stable_observed')
        self.assertEqual(self.run_case('1.04', reruns(count=2))['status'], 'needs_data')
        data = reruns(); data['test_attempts'][1]['environment_id'] = 'other'
        self.assertEqual(self.run_case('1.04', data)['status'], 'needs_data')

    def test_flaky_confirmed_cause_and_invented_quote_rejected(self):
        analyzer = FlakyTestAnalyzer(); facts = analyzer.compute_facts(reruns())
        bad = analyzer.template(facts)
        bad['hypotheses'][0].update(category='network', quote='not in supplied log')
        self.assertEqual(self.run_case('1.04', reruns(), bad)['validation']['source'], 'template_fallback')
        bad = analyzer.template(facts); bad['summary'] = 'Cause confirmée : réseau.'
        self.assertEqual(self.run_case('1.04', reruns(), bad)['validation']['source'], 'template_fallback')

    def test_failure_excerpt_uses_frozen_train_model_and_rules(self):
        result = self.run_case('1.01', {'log': 'building\nAssertionError: assertion failed\nfinished\n'})
        self.assertEqual(result['status'], 'ok')
        self.assertTrue(result['facts']['candidates'])
        self.assertEqual(result['facts']['performance']['char_f1_val'], 0.507)
        candidate = result['facts']['candidates'][0]
        self.assertIn(candidate['excerpt'], result['facts']['log'])
        self.assertEqual(result['validation']['source'], 'rules')

    def test_failure_excerpt_invented_quote_and_model_unavailable(self):
        analyzer = FailureExcerptAnalyzer()
        facts = analyzer.compute_facts(analyzer.collect({'log': 'error: failed\n'}))
        bad = analyzer.template(facts); bad['excerpt'] = 'invented excerpt'
        self.assertEqual(self.run_case('1.01', {'log': 'error: failed\n'}, bad)['validation']['source'], 'rules')
        with patch('hybrid_analyzers.failure_excerpt.load_model', side_effect=OSError()):
            result = self.run_case('1.01', {'log': 'error'})
        self.assertEqual(result['status'], 'needs_data')
        self.assertEqual(self.run_case('1.01', {'log': 'x' * 12001})['status'], 'needs_data')

    def test_coverage_suggestion_invalid_python_or_gap(self):
        analyzer = ChangeCoverageAnalyzer()
        facts = {'gaps': [{'gap_id': 'GAP-001', 'file': 'a.py', 'lines': [2],
                          'enclosing_function': 'f', 'code_excerpt': 'def f():\n return 1', 'existing_tests': []}],
                 'evidence_ids': ['GAP-001', 'COV-001']}
        value = {'pr_risk_summary': 'À vérifier.', 'untested_behaviors': [],
                 'test_suggestions': [{'gap_id': 'GAP-001', 'test_name': 'test_f', 'scenario': 'Cas fourni',
                                       'target_file': 'a.py', 'assertions': [], 'test_code': 'def bad(:'}], 'caveats': []}
        self.assertTrue(any(e['reason'] == 'invalid_python_test_syntax' for e in analyzer.domain(value, facts)))
        value['test_suggestions'][0].update(test_code='def test_f():\n    assert True', function='invented')
        self.assertTrue(any(e['reason'] == 'function_absent_from_excerpt' for e in analyzer.domain(value, facts)))
        value['test_suggestions'][0].update(function='f', lines=[99])
        self.assertTrue(any(e['reason'] == 'line_not_in_gap' for e in analyzer.domain(value, facts)))

    def test_coverage_actual_git_unit_report_and_no_llm_when_covered(self):
        repo = Path(self.tmp.name) / 'repo'; repo.mkdir()
        def git(*args):
            return subprocess.run(['git', *args], cwd=repo, capture_output=True, check=True).stdout.decode().strip()
        git('init')
        (repo / 'a.py').write_text('def f():\n    return 1\n', encoding='utf-8')
        git('add', 'a.py'); git('-c', 'user.name=Unit', '-c', 'user.email=unit@example.invalid', 'commit', '-m', 'base')
        base = git('rev-parse', 'HEAD')
        (repo / 'a.py').write_text('def f():\n    return 2\n', encoding='utf-8')
        git('add', 'a.py'); git('-c', 'user.name=Unit', '-c', 'user.email=unit@example.invalid', 'commit', '-m', 'head')
        head = git('rev-parse', 'HEAD')
        path = repo / 'unit-coverage.json'
        path.write_text(json.dumps({'meta': {'commit_sha': head}, 'files': {'a.py': {'executed_lines': [1, 2], 'missing_lines': []}}}), encoding='utf-8')
        client = FakeLLMClient([])
        result = analyze('3.06', {'repo': str(repo), 'base': base, 'head': head, 'coverage_path': str(path)},
                         client=client, out=self.tmp.name)
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(result['facts']['status'], 'covered')
        self.assertEqual(client.calls, [])
        self.assertEqual(result['facts']['changed_coverage_pct'], 100)


class GitHubSecretTests(unittest.TestCase):
    def test_rate_limit_stops_without_sleeping_past_deadline(self):
        from urllib.error import HTTPError
        from cicd_critical_path.github import RateLimited
        with tempfile.TemporaryDirectory() as directory:
            error = HTTPError('https://api.github.com/unit', 429, 'rate limited', {'Retry-After': '120'}, None)
            with patch('cicd_critical_path.github.urlopen', side_effect=error), patch('cicd_critical_path.github.time.sleep') as sleep:
                with self.assertRaises(RateLimited):
                    GitHubClient(cache=directory, deadline_s=5).get('/repos/unit/repo/actions/runs')
                sleep.assert_not_called()

    def test_cache_tampering_rejected_without_network(self):
        import hashlib
        from cicd_critical_path.algorithm import MissingData
        path = '/repos/unit/repo/actions/runs'
        with tempfile.TemporaryDirectory() as directory:
            cached = Path(directory) / (hashlib.sha256(path.encode()).hexdigest() + '.json')
            cached.write_text(json.dumps({'response': {'changed': True}, 'sha256': 'bad', 'saved_at': 0}), encoding='utf-8')
            with patch('cicd_critical_path.github.urlopen', side_effect=AssertionError('network forbidden')):
                with self.assertRaises(MissingData):
                    GitHubClient(cache=directory).get(path)
    def test_matrix_normalization_unique_observed_axes(self):
        from hybrid_analyzers.github_names import MatrixNameAdapter
        yaml = 'jobs:\n  test:\n    strategy:\n      matrix:\n        os: [linux]\n        include:\n          - os: linux\n            python: "3.12"\n'
        class Client:
            def get(self, path):
                return {'content': base64.b64encode(yaml.encode()).decode()}
            def pages(self, path, key, limit=None):
                return [{'name': 'test (linux)', 'duration_s': 10}, {'name': 'unrelated'}]
        adapter = MatrixNameAdapter(Client())
        adapter.get('/repos/unit/repo/contents/.github/workflows/test.yml')
        rows = adapter.pages('/jobs', 'jobs')
        self.assertEqual(rows[0], {'name': 'test (linux, 3.12)', 'duration_s': 10})
        self.assertEqual(rows[1]['name'], 'unrelated')
    def test_token_only_in_request_headers_never_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            class Response:
                def __enter__(self): return self
                def __exit__(self, *args): pass
                def read(self): return b'{"jobs": []}'
            def fake_open(request, **kwargs):
                self.assertEqual(request.get_header('Authorization'), 'Bearer UNIT_SECRET_NOT_REAL')
                return Response()
            with patch.dict(os.environ, {'GITHUB_TOKEN': 'UNIT_SECRET_NOT_REAL'}), patch('cicd_critical_path.github.urlopen', fake_open):
                client = GitHubClient(cache=directory)
                client.get('/repos/unit/repo/actions/runs/1/jobs')
            self.assertNotIn('UNIT_SECRET_NOT_REAL', ''.join(p.read_text() for p in Path(directory).glob('*.json')))

    def test_mismatched_workflow_excluded_and_flagged(self):
        yaml = 'jobs:\n  a: {}\n'
        class GitHubFake:
            def get(self, path):
                text = yaml if 'ref=good' in path else yaml + '# changed\n'
                return {'encoding': 'base64', 'content': base64.b64encode(text.encode()).decode()}
            def pages(self, path, key, limit=None):
                if key == 'workflow_runs':
                    return [{'id': 1, 'head_sha': 'good', 'conclusion': 'success'}, {'id': 2, 'head_sha': 'old', 'conclusion': 'success'}]
                return [{'name': 'a', 'conclusion': 'success', 'started_at': '2026-01-01T00:00:00Z', 'completed_at': '2026-01-01T00:01:00Z'}]
        with tempfile.TemporaryDirectory() as directory:
            result = analyze('4.09', {'repo': 'unit/repo', 'workflow': 'ci.yml'}, github_client=GitHubFake(),
                             use_llm=False, out=directory)
        self.assertEqual(result['status'], 'ok')
        self.assertTrue(result['facts']['low_confidence'])
        self.assertEqual(result['facts']['metadata']['excluded_runs'][0]['reason'], 'workflow_revision_changed')


if __name__ == '__main__':
    unittest.main()
