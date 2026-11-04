from types import SimpleNamespace

from django.test import SimpleTestCase

from console.presentation import cards
from .hypotheses import HYPOTHESIS_TYPE, changed_functions, derive, failing_calls
from .views import clarify_result

DIFF = ('diff --git a/app.py b/app.py\nindex 4693ad3..12ee743 100644\n--- a/app.py\n+++ b/app.py\n'
        '@@ -2 +2 @@ def add(a, b):\n-    return a + b\n+    return a - b\n')
LOG = ('test_add (test_app.TestAdd.test_add) ... FAIL\r\n\r\nFAIL: test_add (test_app.TestAdd.test_add)\r\n'
       'Traceback (most recent call last):\r\n  File "test_app.py", line 5, in test_add\r\n'
       '    self.assertEqual(add(2, 3), 5)\r\nAssertionError: -1 != 5\r\n\r\nFAILED (failures=1)\r\n')
OBSERVATIONS = [{'id': 'job-1', 'statement': 'Job tests : FAILED; exit_code=1.'},
                {'id': 'job-1-stdout', 'statement': LOG}]
AT = '2026-10-26T20:22:55+00:00'


class HypothesisTests(SimpleTestCase):
    def test_changed_function_called_by_failing_test_becomes_candidate(self):
        self.assertEqual(changed_functions(DIFF), {'add': ['app.py']})
        calls, tests = failing_calls(OBSERVATIONS)
        self.assertEqual((calls, tests), ({'add': ['job-1-stdout']}, ['test_add']))
        rows = derive(OBSERVATIONS, SimpleNamespace(pk='diff-9', payload={'diff': DIFF}), AT)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row['service'], row['hypothesis_type'], row['artifact_id']), ('app.py:add', HYPOTHESIS_TYPE, 'diff-9'))
        self.assertTrue(row['statement'].startswith('Hypothèse non confirmée'))
        self.assertIn('job-1-stdout', row['statement'])
        self.assertEqual((row['observed_at'], row['available_at']), (AT, AT))

    def test_no_overlap_or_no_traceback_gives_no_hypothesis(self):
        other = DIFF.replace('def add', 'def sub')
        self.assertEqual(derive(OBSERVATIONS, SimpleNamespace(pk='d', payload={'diff': other}), AT), [])
        self.assertEqual(derive([{'id': 'x', 'statement': 'Job tests : FAILED'}],
                                SimpleNamespace(pk='d', payload={'diff': DIFF}), AT), [])
        self.assertEqual(derive(OBSERVATIONS, SimpleNamespace(pk='d', payload={}), AT), [])

    def test_application_frame_on_stack_counts(self):
        log = ('Traceback (most recent call last):\n  File "tests/test_math.py", line 9, in test_total\n'
               '    total([1])\n  File "src/maths.py", line 3, in helper\n    raise ValueError\n')
        calls, _ = failing_calls([{'id': 'o', 'statement': log}])
        self.assertEqual(set(calls), {'total', 'helper'})

    def test_card_separates_hypotheses_from_observations(self):
        rows = derive(OBSERVATIONS, SimpleNamespace(pk='d', payload={'diff': DIFF}), AT)
        result = {'status': 'ok', 'analysis': {'explanation': 'x'},
                  'facts': {'observations': OBSERVATIONS + rows, 'candidate_services': ['app.py:add'],
                            'candidate_types': [HYPOTHESIS_TYPE]}}
        card = cards({'2.02': {'state': 'SUCCEEDED', 'result': result}})[0]
        self.assertFalse(card['no_conclusion'])
        self.assertEqual([h['target'] for h in card['hypotheses']], ['app.py:add'])
        self.assertEqual(len(card['observations']), 2)
        self.assertIn('aucune cause n’est confirmée', card['summary'])


PIP_LOG = ('2026-10-29T10:00:01.1Z ERROR: Could not find a version that satisfies the requirement '
           'requests==99.0.0 (from versions: 2.32.3)\n'
           '2026-10-29T10:00:01.1Z ERROR: No matching distribution found for requests==99.0.0\n')
REQ_DIFF = ('diff --git a/requirements.txt b/requirements.txt\nnew file mode 100644\n--- /dev/null\n'
            '+++ b/requirements.txt\n@@ -0,0 +1 @@\n+requests==99.0.0\n')


class DependencyHypothesisTests(SimpleTestCase):
    def test_changed_dependency_that_cannot_be_installed(self):
        rows = derive([{'id': 'pip-1', 'statement': PIP_LOG}],
                      SimpleNamespace(pk='diff-1', payload={'diff': REQ_DIFF}), AT)
        self.assertEqual([(r['service'], r['hypothesis_type']) for r in rows],
                         [('requirements.txt:requests', 'dependance_modifiee_non_installable')])
        self.assertIn('« requests==99.0.0 »', rows[0]['statement'])
        self.assertTrue(rows[0]['statement'].startswith('Hypothèse non confirmée'))
        self.assertIn('pip-1', rows[0]['statement'])

    def test_unchanged_dependency_gets_a_cautious_hypothesis(self):
        rows = derive([{'id': 'pip-1', 'statement': PIP_LOG}],
                      SimpleNamespace(pk='d', payload={'diff': DIFF}), AT)
        self.assertEqual([(r['service'], r['hypothesis_type']) for r in rows],
                         [('dependance:requests', 'dependance_non_installable')])
        self.assertIn('ne la modifie pas', rows[0]['statement'])

    def test_timestamped_github_errors_are_explicit_signals(self):
        from console.presentation import explicit_log_signals
        self.assertEqual(len(explicit_log_signals(PIP_LOG)), 2)


class ClarificationTests(SimpleTestCase):
    def test_1_02_shows_historical_baseline_and_relabels_risk(self):
        row = SimpleNamespace(analyzer='1.02', result={'status': 'ok'},
                              input_snapshot={'previous_runs': 6, 'previous_failures': 3})
        card = {'facts': [{'name': 'Niveau de risque', 'value': 'LOW'}], 'model': '', 'source': 'Règles / calcul'}
        clarify_result(row, card, {'model': 'x'})
        self.assertEqual(card['baseline'], {'failures': 3, 'runs': 6, 'rate': 50})
        self.assertIn('3 échec(s) sur 6', card['notice'])
        self.assertEqual(card['facts'][0]['name'], 'Niveau de risque du modèle exploratoire (à ne pas utiliser seul)')

    def test_model_note_when_backend_profile_differs(self):
        row = SimpleNamespace(analyzer='4.04', result={'status': 'ok'}, input_snapshot={})
        card = {'model': 'idp-qwen3-code-localization-base:q4_k_m', 'source': 'Explication IA', 'facts': []}
        clarify_result(row, card, {'model': 'idp-qwen3-anomaly-403:nab-v1-q4_k_m'})
        self.assertIn('profil propre à l’analyse « Analyse des comportements CI/CD »', card['model_note'])
        self.assertIn('sans fine-tuning', card['model_note'])
        same = {'model': 'm', 'source': 'Explication IA', 'facts': []}
        clarify_result(row, same, {'model': 'm'})
        self.assertNotIn('model_note', same)
