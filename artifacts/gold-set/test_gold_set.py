"""Synthetic, explicitly labelled tests for the Sprint 2 measurement tools."""
import contextlib
import csv
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import collect_candidates as collector  # noqa: E402
import make_annotation_sheet as sheet  # noqa: E402
import measure as metrics  # noqa: E402


class GoldSetTests(unittest.TestCase):
    def test_hit_at_k_uses_inclusive_spans_and_rank(self):
        candidates = [{'start_line': 2, 'end_line': 3}, {'start_line': 7, 'end_line': 8}]
        self.assertEqual(metrics.hit_at_k(candidates, 7, 1), 0)
        self.assertEqual(metrics.hit_at_k(candidates, 7, 3), 1)
        self.assertEqual(metrics.hit_at_k(candidates, 8, 3), 1)
        self.assertEqual(metrics.hit_at_k(candidates, 9, 3), 0)

    def test_candidates_sort_by_score_before_hit_at_k(self):
        unsorted = [{'start_line': 7, 'end_line': 7, 'score': 0.2},
                    {'start_line': 2, 'end_line': 2, 'score': 0.9},
                    {'start_line': 4, 'end_line': 4, 'score': 0.5},
                    {'start_line': 9, 'end_line': 9, 'score': 'invalid'}]
        ranked = metrics._candidates({'facts': {'candidates': unsorted}})
        self.assertEqual(metrics.hit_at_k(ranked, 7, 1), 0)
        self.assertEqual(metrics.hit_at_k(ranked, 7, 3), 1)
        self.assertEqual(ranked[-1]['start_line'], 9)
        unsorted[1]['score'], unsorted[0]['score'] = 0.2, 0.9
        ranked = metrics._candidates({'facts': {'candidates': unsorted}})
        self.assertEqual(metrics.hit_at_k(ranked, 7, 1), 1)

    def test_window_lines_map_to_original_log(self):
        lines = [f'ordinary line {i}' for i in range(35)]
        lines[3] = 'E   AssertionError: synthetic first failure'
        lines[30] = '2026-10-02T12:54:32.1Z E           ResourceWarning: synthetic decisive error'
        excerpt, mapping = metrics.window_mapping('\n'.join(lines))
        self.assertEqual(len(mapping), len(excerpt.splitlines()))
        self.assertEqual(mapping[excerpt.splitlines().index(lines[30])], 31)
        self.assertIn(None, mapping)  # An omitted span cannot become a false hit.
        self.assertEqual(metrics.hit_at_k([{'source_lines': [3, 4, 31]}], 20, 1), 0)

    def test_window_mapping_preserves_final_empty_line(self):
        log = 'setup\nE   AssertionError: synthetic failure\n\n'
        excerpt, mapping = metrics.window_mapping(log)
        self.assertEqual(excerpt, 'setup\nE   AssertionError: synthetic failure\n')
        self.assertEqual(mapping, [1, 2, 3])
        self.assertEqual(len(mapping), len(excerpt.split('\n')))

    def test_naive_baseline_selects_first_error(self):
        log = 'setup\nERROR: synthetic summary\nE   AssertionError: synthetic decisive error'
        self.assertEqual(metrics.naive_error_line(log), 2)
        self.assertIsNone(metrics.naive_error_line('setup\nall fine'))

    def test_deduplicated_group_scores_average_per_failure_text(self):
        first = {'log': '2026-01-01T10:00:00Z E   AssertionError: synthetic',
                 'decisive_line': 1, 'cause_category': 'test_failure'}
        repeated = {'log': '2026-01-02T10:00:00Z E   AssertionError: synthetic',
                    'decisive_line': 1, 'cause_category': 'test_failure'}
        other = {'log': 'Error: synthetic config', 'decisive_line': 1, 'cause_category': 'config'}
        self.assertEqual(metrics.failure_group(first), metrics.failure_group(repeated))
        self.assertNotEqual(metrics.failure_group(first), metrics.failure_group(other))
        def row(example, score):
            return {'group': metrics.failure_group(example),
                    'full': {1: score, 3: 1}, 'windows': {1: score, 3: 1},
                    'hybrid': {1: score, 3: 1}, 'naive_error': {1: score}}
        grouped = metrics.deduplicated_scores([row(first, 1), row(repeated, 0), row(other, 1)])
        self.assertEqual(grouped['n_groups'], 2)
        self.assertEqual(grouped['hybrid']['hit_at_1'], 0.75)
        self.assertEqual(grouped['windows']['hit_at_3'], 1.0)
        self.assertIsNone(grouped['naive_error']['hit_at_3'])

    def test_evaluation_rates_with_synthetic_labels(self):
        log = 'setup\nERROR: synthetic summary\nE   AssertionError: synthetic decisive error'
        def analyzer(text, output_dir):
            decisive = next(i for i, line in enumerate(text.splitlines(), 1) if 'AssertionError' in line)
            return {'facts': {'candidates': [{'start_line': decisive, 'end_line': decisive, 'score': 1.0}]}}
        result = metrics.evaluate_101([{'log': log, 'decisive_line': 3}], analyzer=analyzer)
        self.assertEqual(result['full']['hit_at_1'], 1.0)
        self.assertEqual(result['windows']['hit_at_3'], 1.0)
        self.assertEqual(result['naive_error']['hit_at_1'], 0.0)
        self.assertEqual(result['significance'], 'résultats non significatifs (N=1)')

    def test_strict_failure_counts_hybrid_crash_as_miss(self):
        log = 'setup\nE   AssertionError: synthetic decisive error\n\n'
        def analyzer(text, output_dir):
            return {'facts': {'candidates': [{'start_line': 2, 'end_line': 2, 'score': 1.0}]}}
        example = {'log': log, 'decisive_line': 2, 'cause_category': 'test_failure'}
        with patch.object(metrics, 'rank_decisive', side_effect=ValueError('synthetic crash')):
            result = metrics.evaluate_101_strict([example], analyzer=analyzer)
        self.assertEqual(result['n'], 1)
        self.assertEqual(result['crashes'], {'full': 0, 'windows': 0, 'naive_error': 0, 'hybrid': 1})
        self.assertEqual(result['hybrid'], {'hit_at_1': 0.0, 'hit_at_3': 0.0})
        self.assertEqual(result['deduplicated']['hybrid']['hit_at_1'], 0.0)

    def test_absent_human_annotations_refuse_measurement_without_output(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / 'manifest.json').write_text(json.dumps({'logs': []}), encoding='utf-8')
            with (directory / 'annotations.csv').open('w', newline='', encoding='utf-8') as stream:
                writer = csv.DictWriter(stream, fieldnames=sheet.FIELDS)
                writer.writeheader()
            with self.assertRaisesRegex(ValueError, 'annotations_missing'):
                metrics.measure(directory)
            self.assertFalse((directory / 'evaluation-baseline.json').exists())
            self.assertFalse((directory / 'evaluation-baseline.md').exists())

    def test_measure_directory_option(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(metrics, 'measure', return_value={'idea_1_01': {'n': 1}}) as run:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(metrics.main(['--directory', temp]), 0)
            run.assert_called_once_with(Path(temp))

    def test_holdout_freeze_rejects_changed_method(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            holdout = root / 'holdout'
            holdout.mkdir()
            hashes = {}
            for relative in metrics.FROZEN_FILES:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('fixed method', encoding='utf-8')
                hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
            (holdout / 'FROZEN.json').write_text(json.dumps({'frozen_at': '2026-10-25', 'sha256': hashes}), encoding='utf-8')
            metrics.verify_frozen(holdout, root=root, holdout=holdout)
            (root / metrics.FROZEN_FILES[0]).write_text('changed method', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'holdout_method_changed'):
                metrics.verify_frozen(holdout, root=root, holdout=holdout)

    def test_annotation_sheet_numbers_lines_and_preserves_human_labels(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / 'candidates').mkdir()
            raw = b'line one\nE   AssertionError: synthetic boom\n'
            (directory / 'candidates' / 'example__1__2.log').write_bytes(raw)
            record = {'file': 'example__1__2.log', 'run_id': 1, 'job_id': 2,
                      'sha256': hashlib.sha256(raw).hexdigest()}
            (directory / 'manifest.json').write_text(json.dumps({'logs': [record]}), encoding='utf-8')
            self.assertEqual(sheet.make_sheet(directory), 1)
            numbered = (directory / 'candidates' / 'example__1__2.numbered.txt').read_text(encoding='utf-8')
            self.assertIn('2 | E   AssertionError', numbered)
            path = directory / 'annotations.csv'
            with path.open(newline='', encoding='utf-8') as stream:
                rows = list(csv.DictReader(stream))
            rows[0]['decisive_line'] = '2'
            with path.open('w', newline='', encoding='utf-8') as stream:
                writer = csv.DictWriter(stream, fieldnames=sheet.FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            sheet.make_sheet(directory)
            with path.open(newline='', encoding='utf-8') as stream:
                self.assertEqual(list(csv.DictReader(stream))[0]['decisive_line'], '2')

    def test_annotation_sheet_directory_option(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / 'manifest.json').write_text('{"logs": []}', encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sheet.main(['--directory', temp]), 0)
            self.assertTrue((directory / 'annotations.csv').exists())

    def test_token_never_appears_in_collector_output_or_manifest(self):
        secret = 'synthetic-ghp-secret-never-print'
        def failing_client(name, *, token):
            raise Exception(token)
        with tempfile.TemporaryDirectory() as temp:
            result = collector.collect_candidates(temp, token=secret, repositories=('encode/httpx',),
                                                  client_factory=failing_client)
            self.assertNotIn(secret, json.dumps(result))
            self.assertNotIn(secret, (Path(temp) / 'manifest.json').read_text(encoding='utf-8'))
        output = io.StringIO()
        with patch.dict(os.environ, {'GH_T': ''}), contextlib.redirect_stdout(output):
            self.assertEqual(collector.main([]), 0)
        self.assertIn('GH_T absent', output.getvalue())
        self.assertNotIn(secret, output.getvalue())

    def test_collector_directory_option(self):
        expected = {'status': 'collected', 'logs_collected': 0, 'runs_checked': 0}
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {'GH_T': 'synthetic-secret'}), \
                patch.object(collector, 'collect_candidates', return_value=expected) as run:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(collector.main(['--directory', temp, '--repository', 'new/example']), 0)
            self.assertEqual(run.call_args.kwargs['directory'], Path(temp))
            self.assertEqual(run.call_args.kwargs['repositories'], ['new/example'])

    def test_holdout_rejects_seen_repository_before_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            holdout = Path(temp) / 'holdout'
            with patch.object(collector, 'HOLDOUT', holdout):
                with self.assertRaisesRegex(ValueError, 'holdout_repository_seen_before'):
                    collector.collect_candidates(holdout, token='synthetic-secret',
                                                 repositories=('encode/httpx',))
            self.assertFalse(holdout.exists())

    def test_recall_requires_ten_human_references(self):
        self.assertEqual(metrics.evaluate_107([{'similar_incident': 'synthetic-other.log'}], {})['status'],
                         'non mesuré (N=1<10)')

    def test_recall_at_five_with_ten_synthetic_references(self):
        timestamp = '2026-10-02T12:54:32Z'
        corpus = {'synthetic-other.log': {'log': 'same synthetic error', 'completed_at': timestamp}}
        examples = [{'file': f'synthetic-{i}.log', 'log': 'same synthetic error',
                     'completed_at': timestamp, 'similar_incident': 'synthetic-other.log'} for i in range(10)]
        def retriever(payload):
            return {'output': {'matches': [{'id': 'synthetic-other.log'}]}}
        result = metrics.evaluate_107(examples, corpus, retriever=retriever)
        self.assertEqual((result['n'], result['recall_at_5']), (10, 1.0))

    def test_collector_is_idempotent_on_synthetic_api(self):
        sha = 'a' * 40
        calls = []
        class FakeGitHub:
            def __init__(self, name, *, token):
                self.name = name
            def get(self, suffix, *, binary=False):
                if suffix == '/actions/runs?per_page=30&page=1':
                    return {'workflow_runs': [{'id': 7, 'run_attempt': 1, 'head_sha': sha,
                                               'status': 'completed', 'conclusion': 'failure'}]}
                if suffix == '/actions/runs/7/attempts/1':
                    return {'id': 7, 'run_attempt': 1, 'head_sha': sha, 'conclusion': 'failure'}
                if suffix == '/actions/jobs/9/logs' and binary:
                    calls.append('download')
                    return b'E   AssertionError: synthetic failure\n'
                raise AssertionError('unexpected request')
            def listing(self, suffix, key, maximum=60):
                return [{'id': 9, 'run_id': 7, 'run_attempt': 1, 'head_sha': sha,
                         'conclusion': 'failure', 'completed_at': '2026-10-02T12:54:32Z'}]
        with tempfile.TemporaryDirectory() as temp:
            first = collector.collect_candidates(temp, token='synthetic-secret',
                                                 repositories=('encode/httpx',), client_factory=FakeGitHub)
            second = collector.collect_candidates(temp, token='synthetic-secret',
                                                  repositories=('encode/httpx',), client_factory=FakeGitHub)
            self.assertEqual((first['logs_collected'], second['logs_collected']), (1, 0))
            self.assertEqual(calls, ['download'])
            self.assertEqual(len(json.loads((Path(temp) / 'manifest.json').read_text())['logs']), 1)


if __name__ == '__main__':
    unittest.main()
