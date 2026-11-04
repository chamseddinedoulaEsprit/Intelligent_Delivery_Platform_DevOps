from django.test import SimpleTestCase

from .workflow_graph import WorkflowGraphError, observed_graph, parse_jobs

WORKFLOW = """name: CI
on: [push]   # trigger
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - run: make build
  test:
    name: Unit tests
    needs: build
    runs-on: ubuntu-latest
    steps:
      - run: pytest tests/
  package:
    needs: [build, test]
    runs-on: ubuntu-latest
    steps:
      - run: echo done
"""
IMPORTED = [{'job_key': 'gha-1', 'name': 'build'}, {'job_key': 'gha-2', 'name': 'Unit tests'},
            {'job_key': 'gha-3', 'name': 'package'}]
STATS = {'gha-1': {'duration_s': 120, 'samples': 1}, 'gha-2': {'duration_s': 60, 'samples': 1},
         'gha-3': {'duration_s': 30, 'samples': 1}}


class WorkflowGraphTests(SimpleTestCase):
    def code(self, *args):
        with self.assertRaises(WorkflowGraphError) as caught:
            observed_graph(*args) if len(args) == 3 else parse_jobs(*args)
        return caught.exception.code

    def test_simple_and_inline_list_needs(self):
        graph = observed_graph(WORKFLOW, STATS, IMPORTED)
        self.assertEqual(graph['nodes'], {'gha-1': 2.0, 'gha-2': 1.0, 'gha-3': 0.5})
        self.assertEqual({(e['from'], e['to']) for e in graph['edges']},
                         {('gha-1', 'gha-2'), ('gha-1', 'gha-3'), ('gha-2', 'gha-3')})
        self.assertTrue(all(e['kind'] == 'hard' for e in graph['edges']))

    def test_block_list_needs_at_both_indents(self):
        for item_indent in ('      ', '    '):
            with self.subTest(indent=len(item_indent)):
                text = ('jobs:\n  a:\n    runs-on: x\n  b:\n    runs-on: x\n  c:\n    needs:\n'
                        f'{item_indent}- a\n{item_indent}- b\n    runs-on: x\n')
                self.assertEqual(parse_jobs(text)['c']['needs'], ['a', 'b'])

    def test_unknown_needed_job_is_refused(self):
        self.assertEqual(self.code('jobs:\n  a:\n    needs: ghost\n    runs-on: x\n'), 'needs_unknown_job')

    def test_matrix_and_reusable_workflows_are_refused(self):
        matrix = 'jobs:\n  t:\n    strategy:\n      matrix:\n        py: [3.11, 3.12]\n    runs-on: x\n'
        self.assertEqual(self.code(matrix), 'matrix_unsupported')
        self.assertEqual(self.code('jobs:\n  r:\n    uses: org/repo/.github/workflows/x.yml@v1\n'),
                         'reusable_workflow_unsupported')

    def test_anchors_and_expression_names_are_refused(self):
        self.assertEqual(self.code('jobs:\n  a: &base\n    runs-on: x\n'), 'anchors_unsupported')
        self.assertEqual(self.code('jobs:\n  a:\n    name: Test ${{ matrix.os }}\n    runs-on: x\n'),
                         'name_expression_unsupported')

    def test_mapping_must_be_exact(self):
        duplicate = 'jobs:\n  a:\n    name: same\n    runs-on: x\n  b:\n    name: same\n    runs-on: x\n'
        self.assertEqual(self.code(duplicate, STATS, IMPORTED), 'mapping_ambiguous')
        renamed = [*IMPORTED[:2], {'job_key': 'gha-3', 'name': 'package (ubuntu)'}]
        self.assertEqual(self.code(WORKFLOW, STATS, renamed), 'mapping_ambiguous')
        self.assertEqual(self.code(WORKFLOW, STATS, IMPORTED[:2]), 'mapping_incomplete')

    def test_missing_duration_is_refused(self):
        self.assertEqual(self.code(WORKFLOW, {'gha-1': {'duration_s': 1}}, IMPORTED), 'duration_missing')

    def test_unreadable_text_is_refused(self):
        self.assertEqual(self.code('name: CI\non: push\n'), 'workflow_unparsed')
        self.assertEqual(self.code('jobs:\n\ta:\n'), 'workflow_unparsed')
