"""Regressions found by the end-to-end validation robot (artifacts/validation-e2e-20261031)."""
from django.test import SimpleTestCase

from console.presentation import cards, critical_path
from delivery.services.dispatch import BACKEND_ROW_FIELDS
from supervisor.guardrails import check_text

PROFILE_409 = {'results': [{'specialist': {'computed': {'decision': 'critical_path', 'data': {
    'path': ['checks', 'build', 'tests'], 'duration_min': 0.020601}}}}]}


def guarded_404(**changes):
    row = {'idea': '4.04', 'status': 'blocked', 'model_called': True, 'rejected_by_guard': True,
           'error': 'unknown_evidence_reference', 'authorizes_execution': False,
           'response': {'message': {'content': '{"evidence_ids": ["INVENTED"]}'}},
           'specialist': {'authorizes_execution': False, 'computed': {'status': 'computed', 'decision': 'descriptive',
                          'authorizes_execution': False, 'data': {'cohorts': {'c': {'count': 18}}}}}}
    row.update(changes)
    return {'authorizes_execution': False, 'completed': 1, 'results': [row]}


class RefusedExplanationTests(SimpleTestCase):
    """Robot pass 4: the 4.04 model cited an invented evidence id; the backend guard refused its text.
    The specialist calculation (done before the model call) must stay visible, without model text."""

    def test_calculation_kept_when_only_the_model_text_is_refused(self):
        from console.result_contract import result_error
        self.assertEqual(result_error(guarded_404(), '4.04'), '')
        card = cards({'4.04': {'state': 'SUCCEEDED', 'result': guarded_404()}})[0]
        self.assertIn('référence de preuve inventée', card['notice'])
        self.assertNotIn('INVENTED', card['summary'] + card['notice'])

    def test_other_blocks_stay_rejected(self):
        from console.result_contract import result_error
        self.assertTrue(result_error(guarded_404(model_called=False, rejected_by_guard=False), '4.04'))   # no calculation step reached
        self.assertTrue(result_error(guarded_404(authorizes_execution=True), '4.04'))
        broken = guarded_404()
        broken['results'][0]['specialist']['computed']['status'] = 'rejected'
        self.assertTrue(result_error(broken, '4.04'))
        unsafe = guarded_404()
        unsafe['results'][0]['specialist']['computed']['authorizes_execution'] = True
        self.assertTrue(result_error(unsafe, '4.04'))


class IdentifierMisuseTests(SimpleTestCase):
    FACTS = {'idea': '4.09', 'duration_min': 0.020601}

    def test_identifier_used_as_a_value_is_refused(self):
        self.assertIn('invented_numbers', check_text('Le chemin dure 4.09 unités.', self.FACTS, identifiers=('4.09',)))
        self.assertIn('invented_numbers', check_text('Une durée de 4.09 minutes.', self.FACTS, identifiers=('4.09',)))
        self.assertIn('invented_numbers', check_text('La similarité est de 1,07.', {'idea': '1.07'}, identifiers=('1.07',)))

    def test_identifier_used_as_a_name_is_accepted(self):
        self.assertEqual(check_text('L’analyse 4.09 montre un chemin de 0.020601 minute.', self.FACTS,
                                    identifiers=('4.09',)), [])
        self.assertEqual(check_text('Les analyses 1.01 et 2.02 confirment l’échec du test.', {}, identifiers=('1.01', '2.02')), [])


class PresentationFixTests(SimpleTestCase):
    def test_critical_path_read_from_profile_format(self):
        self.assertEqual(critical_path(PROFILE_409), ['checks', 'build', 'tests'])
        card = cards({'4.09': {'state': 'SUCCEEDED', 'result': PROFILE_409}})[0]
        self.assertIn({'name': 'Chemin critique calculé', 'value': ['checks', 'build', 'tests']}, card['facts'])

    def test_nested_policy_results_become_readable_facts(self):
        ranking = {'status': 'needs_data', 'facts': {'policy_ranking': {'data': {
            'ranked': [{'id': 'rerun-tests'}], 'rejected': [{'id': 'unsafe-prod', 'reasons': ['environment_not_allowed']}]}}}}
        facts = {f['name']: f['value'] for f in cards({'2.08': {'state': 'NEEDS_DATA', 'result': ranking}})[0]['facts']}
        self.assertEqual(facts['Actions admissibles, par ordre de préférence'], ['rerun-tests'])
        self.assertEqual(facts['Actions refusées par la politique'], ['unsafe-prod (environnement non autorisé)'])
        risk = {'status': 'needs_data', 'facts': {'policy': {'data': {'risk_tier': 'bounded', 'evidence_completeness': 1.0}}}}
        facts = {f['name']: f['value'] for f in cards({'2.01': {'state': 'NEEDS_DATA', 'result': risk}})[0]['facts']}
        self.assertEqual(facts['Niveau de risque de l’action'], 'borné (contrôles satisfaits)')
        self.assertNotIn('Contrôles de politique', facts)

    def test_backend_row_fields_match_backend_schema(self):
        self.assertEqual(BACKEND_ROW_FIELDS['components'], ('location', 'signatures', 'contradiction_signatures'))
        self.assertNotIn('available_at', BACKEND_ROW_FIELDS['iac_resources'])
