"""Synthetic checks for syntax rules and source-line preservation."""

from django.test import SimpleTestCase

from .hybrid_excerpt import rank_decisive


def no_candidates(log, output_dir):
    return {'facts': {'candidates': []}}


class HybridExcerptTests(SimpleTestCase):
    def test_generic_explicit_error_syntax(self):
        cases = (
            '##[error]Artifact could not be uploaded',
            '2026-01-02T03:04:05Z E           AssertionError: synthetic',
            'E   ValueError: synthetic',
            'Error: synthetic configuration rejected',
            'error: synthetic build failure',
            'check.....................................Failed',
            'FAILED tests/test_example.py::test_synthetic',
        )
        for line in cases:
            with self.subTest(line=line):
                ranked = rank_decisive('setup\n' + line, analyzer=no_candidates)
                self.assertEqual((ranked[0]['start_line'], ranked[0]['end_line']), (2, 2))
                self.assertEqual(ranked[0]['source'], 'generic_rule')

    def test_traceback_selects_last_exception(self):
        log = ('Traceback (most recent call last):\n  File "x.py", line 1\n'
               'ValueError: first\nRuntimeError: final')
        ranked = rank_decisive(log, analyzer=no_candidates)
        self.assertEqual([(row['start_line'], row['source']) for row in ranked],
                         [(4, 'generic_traceback')])

    def test_summary_and_exit_code_are_excluded(self):
        log = ('5 failed, 2 passed\n##[error]Process completed with exit code 1\n'
               'Everything fine\nHELLO   world')
        self.assertEqual(rank_decisive(log, analyzer=no_candidates), [])

    def test_window_candidate_renumbering_and_no_duplicate(self):
        lines = [f'ordinary {i}' for i in range(35)]
        lines[29] = 'E   AssertionError: synthetic decisive line'
        def analyzer(excerpt, output_dir):
            index = excerpt.splitlines().index(lines[29]) + 1
            return {'facts': {'candidates': [
                {'start_line': index, 'end_line': index, 'score': 0.9},
                {'start_line': index - 1, 'end_line': index - 1, 'score': 0.8}]}}
        ranked = rank_decisive('\n'.join(lines), analyzer=analyzer)
        self.assertEqual([(row['start_line'], row['source']) for row in ranked],
                         [(30, 'generic_rule'), (29, 'engine_1_01_window')])

    def test_empty_without_marker_or_engine_candidate(self):
        self.assertEqual(rank_decisive('setup\nall good', analyzer=no_candidates), [])

    def test_window_with_final_empty_line_keeps_source_number(self):
        log = 'setup\nE   AssertionError: synthetic decisive failure\n\n'
        ranked = rank_decisive(log, analyzer=no_candidates)
        self.assertEqual((ranked[0]['start_line'], ranked[0]['end_line']), (2, 2))
        self.assertEqual(ranked[0]['source'], 'generic_rule')
