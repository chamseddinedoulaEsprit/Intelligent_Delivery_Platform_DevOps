"""Offline fixtures are UNIT data only, never reliable datasets."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
from pipeline_prototypes.preprocessing import build_frame, partition
from pipeline_prototypes.dependencies import parse_manifest, dependency_paths, scan, OSVClient
from pipeline_prototypes.service import analyze, ENDPOINTS
from pipeline_prototypes.observed_data import validate_rows
from pipeline_prototypes.ranking_metrics import evaluate_ranking
from pipeline_prototypes.root_cause import RootCauseAnalyzer
from pipeline_prototypes.rca_baseline import rank_metrics
from explainer_core.llm_client import FakeLLMClient


class PrototypeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        for name in ('requests.sessions.Session.request', 'urllib.request.urlopen'):
            p = patch(name, side_effect=AssertionError('network forbidden')); p.start(); self.addCleanup(p.stop)

    def call(self, idea, inputs, **kwargs):
        return analyze(idea, inputs, out=self.tmp.name, **kwargs)

    def test_seven_contracts_missing_data_no_fabricated_probability(self):
        for idea in ENDPOINTS.values():
            with self.subTest(idea=idea):
                output = self.call(idea, {})
                self.assertIn(output['status'], ('needs_data', 'error'))
                self.assertFalse(output['authorizes_execution'])
                self.assertEqual(output['status_label'], 'prototype')

    def test_structural_diff_escapes_pointer_and_authorization_unknown(self):
        output = self.call('3.04', {'expected_config': {'a/b': 1}, 'current_config': {'a/b': 2}, 'reference_version': 'unit'})
        self.assertEqual(output['status'], 'ok')
        self.assertEqual(output['facts']['changes'][0]['path'], '/a~1b')
        self.assertIsNone(output['facts']['changes'][0]['authorized'])
        self.assertEqual(output['facts']['severity'], 'UNKNOWN')
        self.assertIsNone(output['facts']['drift_score'])

    def test_authorization_policy_not_inferred_from_difference(self):
        output = self.call('3.04', {'expected_config': {'replicas': 3}, 'current_config': {'replicas': 1},
                                  'reference_version': 'unit', 'approved_changes': ['/replicas'],
                                  'rules': [{'id': 'RULE-001', 'path': '/replicas', 'equals': 3, 'severity': 'HIGH'}]})
        self.assertTrue(output['facts']['changes'][0]['authorized'])
        self.assertEqual(output['facts']['severity'], 'HIGH')

    def test_yaml_duplicate_key_rejected(self):
        output = self.call('3.04', {'expected_config': 'x: 1\nx: 2', 'current_config': 'x: 3', 'format': 'yaml', 'reference_version': 'unit'})
        self.assertEqual(output['status'], 'error')

    def test_requirements_unpinned_is_unknown_not_safe(self):
        graph = parse_manifest('requirements.txt', 'requests>=2\nflask==1.0\n')
        self.assertFalse(graph['transitives_complete'])
        self.assertEqual(graph['packages'][0]['version'], '1.0')
        with self.assertRaises(ValueError): parse_manifest('pom.xml', '<project/>')

    def test_npm_transitive_lock_resolution_and_graph_cycle(self):
        raw = {'lockfileVersion': 3, 'packages': {'': {'dependencies': {'a': '1'}},
               'node_modules/a': {'version': '1.0.0', 'dependencies': {'b': '1'}},
               'node_modules/b': {'version': '1.0.0', 'dependencies': {'a': '1'}}}}
        graph = parse_manifest('package-lock.json', json.dumps(raw))
        paths = dependency_paths(graph['packages'], graph['roots'], graph['dependencies'])
        self.assertEqual(len(paths), 2)
        b = next(p['id'] for p in graph['packages'] if p['name'] == 'b')
        self.assertEqual(len(paths[b]), 2)

    def test_osv_results_are_source_of_truth_fixed_version_not_guessed(self):
        class Client:
            def query(self, ecosystem, name, version):
                return {'vulns': [{'id': 'OSV-UNIT', 'database_specific': {'severity': 'HIGH'},
                                  'affected': [{'package': {'ecosystem': ecosystem, 'name': name},
                                                'ranges': [{'events': [{'introduced': '0'}, {'fixed': '2.0'}]}]}]}]}
        graph = {'packages': [{'id': 'a', 'ecosystem': 'PyPI', 'name': 'unit', 'version': '1.0'}],
                 'roots': ['a'], 'dependencies': [], 'transitives_complete': True}
        output = self.call('3.03', graph, osv_client=Client())
        self.assertEqual(output['status'], 'ok')
        finding = output['facts']['findings'][0]
        self.assertEqual(finding['vulnerability'], 'OSV-UNIT')
        self.assertEqual(finding['fixed_versions_declared'], ['2.0'])
        self.assertIsNone(finding['fixed_version'])
        self.assertIsNone(finding['risk_score'])

    def test_osv_transport_failure_not_empty_clean_scan(self):
        class Client:
            def query(self, *args): raise TimeoutError('unit')
        graph = {'packages': [{'id': 'a', 'ecosystem': 'npm', 'name': 'unit', 'version': '1'}], 'roots': ['a'], 'transitives_complete': True}
        output = self.call('3.03', graph, osv_client=Client())
        self.assertEqual(output['status'], 'needs_data')
        self.assertEqual(len(output['facts']['query_failures']), 1)

    def test_osv_cache_tampering_fail_closed(self):
        import hashlib
        payload = {'package': {'ecosystem': 'PyPI', 'name': 'unit'}, 'version': '1'}
        key = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        Path(self.tmp.name, key + '.json').write_text(json.dumps({'response': {}, 'sha256': 'bad', 'fetched_at_epoch': 0}))
        with self.assertRaises(ValueError): OSVClient(self.tmp.name).query('PyPI', 'unit', '1')

    def test_action_risk_keeps_probability_and_confidence_unknown(self):
        output = self.call('2.01', {'decision_at': '2026-01-02T00:00:00Z',
                                  'action': {'destructive': False, 'reversible': True},
                                  'checks': {'preconditions': True, 'backup': True, 'restoration_test': True, 'scope_verified': True}})
        self.assertEqual(output['status'], 'needs_data')
        self.assertIsNone(output['facts']['probability_of_failure'])
        self.assertIsNone(output['facts']['confidence'])

    def test_observed_dataset_rejects_llm_labels_and_temporal_leakage(self):
        row = {'source': 'unit', 'source_revision': 'sha-unit', 'license': 'unit', 'project': 'unit',
               'incident_id': 'i', 'decision_at': '2026-01-02T00:00:00Z', 'features_available_at': '2026-01-01T00:00:00Z',
               'outcome_available_at': '2026-01-03T00:00:00Z', 'label_origin': 'llm', 'action_id': 'a', 'action_failed': False, 'measured_impact': 1}
        valid, rejected = validate_rows([row], 'action_risk'); self.assertFalse(valid)
        row['label_origin'] = 'executed_tool_observation'; row['features_available_at'] = '2026-01-04T00:00:00Z'
        self.assertFalse(validate_rows([row], 'action_risk')[0])

    def test_ranking_independent_grades_and_known_result(self):
        with self.assertRaises(ValueError): evaluate_ranking(['a', 'b'], {'a': 1})
        metrics = evaluate_ranking(['a', 'b'], {'a': 1, 'b': 0}, k=2)
        self.assertEqual(metrics['ndcg_at_k'], 1)
        self.assertEqual(metrics['mrr_at_k'], 1)

    def test_root_cause_valid_and_unlinked_or_invented_rejected(self):
        inputs = {'decision_at': '2026-01-02T00:00:00Z', 'observations': [
            {'id': 'E-001', 'available_at': '2026-01-01T00:00:00Z', 'service': 'payment', 'text': 'memory anomaly', 'hypothesis_type': 'memory'}]}
        analyzer = RootCauseAnalyzer(); facts = analyzer.compute_facts(inputs); good = analyzer.template(facts)
        output = self.call('2.02', inputs, client=FakeLLMClient([good]))
        self.assertEqual(output['validation']['source'], 'llm')
        self.assertIsNone(output['analysis']['confidence'])
        bad = {**good, 'root_cause_service': 'invented'}
        output = self.call('2.02', inputs, client=FakeLLMClient([bad, bad]))
        self.assertEqual(output['validation']['source'], 'template_fallback')

    def test_preprocessing_does_not_use_future_outcome_history(self):
        rows = []
        for i in range(30):
            rows.append({'run_id': i, 'repo': 'unit/repo', 'repo_name': None, 'commit_sha': format(i, '040x'), 'head_sha': None,
                         'conclusion': 'failure' if i % 2 else 'success', 'created_at': f'2026-01-01T00:{i:02d}:00Z',
                         'updated_at': '2026-01-03T00:00:00Z', 'committed_date': '2025-12-31T00:00:00Z', 'commit_date': None,
                         'duration': 100, 'additions': 1, 'deletions': 1, 'total_churn': 2, 'files_modified': 1,
                         'num_parents': 1, 'msg_len': 5, 'is_merge': False, 'workflow_id': 1, 'run_attempt': 1})
        path = Path(self.tmp.name) / 'unit.csv'; pd.DataFrame(rows).to_csv(path, index=False)
        parts, audit = build_frame(path)
        self.assertEqual(audit['historical_feature_rows'], 0)
        for frame in parts.values():
            self.assertTrue(frame['previous_failure_rate'].isna().all())
        self.assertNotIn('duration', audit['features'])

    def test_rank_metrics_ignores_case_name_and_label(self):
        frame = pd.DataFrame({'time': np.arange(40), 'a_cpu': [1.] * 20 + [10.] * 20,
                              'b_mem': [2.] * 40})
        ranked = rank_metrics(frame, 20)
        self.assertEqual(ranked[0]['service'], 'a')


if __name__ == '__main__': unittest.main()
