from types import SimpleNamespace

from django.test import SimpleTestCase, override_settings

from .experience import build_answer, humanize, tidy_card


def item(analyzer, status='SUCCEEDED', card=None, result=True):
    return {'row': SimpleNamespace(analyzer=analyzer, status=status, result={'status': 'ok'} if result else {}),
            'card': card or {}}


RUN_FAILED = SimpleNamespace(status='FAILED')
JOBS = [{'job': SimpleNamespace(status='SUCCEEDED', job_key='build')},
        {'job': SimpleNamespace(status='FAILED', job_key='tests')}]


@override_settings(IDP_AGENTIC_ORCHESTRATOR=True)
class AnswerFirstTests(SimpleTestCase):
    def test_answer_puts_decisive_line_and_hypothesis_first(self):
        rows = [item('1.01', card={'log_signals': [{'excerpt': 'AssertionError: -1 != 5'}]}),
                item('2.02', card={'hypotheses': [{'target': 'app.py:add', 'statement': 'Hypothèse non confirmée : …'}]}),
                item('1.04', status='WAITING_DATA', result=False)]
        answer = build_answer(RUN_FAILED, JOBS, rows, backend_connected=True, can_ask=True)
        self.assertEqual(answer['headline'], 'Le pipeline a échoué au job « tests ».')
        self.assertEqual([p['idea'] for p in answer['points']], ['1.01', '2.02'])
        self.assertIn('app.py:add', answer['points'][1]['text'])
        self.assertEqual(answer['action']['kind'], 'ask')
        self.assertEqual(answer['action']['label'], 'Analyser cet échec avec l’Agent')
        self.assertEqual([i['row'].analyzer for i in answer['others']], ['1.04'])
        self.assertFalse(answer['pending'])

    def test_one_primary_action_by_situation(self):
        self.assertEqual(build_answer(RUN_FAILED, JOBS, [], backend_connected=False, can_ask=True)['action']['kind'], 'connect')
        self.assertIsNone(build_answer(RUN_FAILED, JOBS, [], backend_connected=True, can_ask=False)['action'])
        running = build_answer(SimpleNamespace(status='RUNNING'), [], [], backend_connected=True, can_ask=True)
        self.assertIsNone(running['action']); self.assertTrue(running['pending'])

    def test_raw_lists_become_readable_french(self):
        self.assertEqual(humanize([]), 'aucun')
        self.assertEqual(humanize(['Risk categories are product policy.']),
                         'Les niveaux de risque sont une convention du produit.')
        card = {'facts': [{'name': 'Limites du calcul', 'value': ['Failure probability not validated for this application.']}],
                'notice': 'F1 validation 0,507', 'caveats': []}
        tidy_card(card, '1.01')
        self.assertEqual(card['facts'][0]['value'], 'Probabilité d’échec non validée pour cette application.')
        self.assertEqual((card['notice'], card['tech_notice']), ('', 'F1 validation 0,507'))
