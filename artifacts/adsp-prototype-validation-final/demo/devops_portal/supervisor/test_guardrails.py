import hashlib
import json
import uuid
from types import SimpleNamespace
from django.test import SimpleTestCase
from delivery.models import encoded
from .guardrails import check_text, causal_overclaims, invented_numbers, generated_texts, facts_without_texts
from .evaluation import evaluate_step


class GuardrailTests(SimpleTestCase):
    def test_numbers_present_or_transformed_are_accepted(self):
        facts = {'similarity': 0.5941, 'median': 10.0, 'duration': 1.3666}
        self.assertEqual(invented_numbers('Similitude de 59,41 %, médiane 10, durée 1,37 min.', facts), [])

    def test_invented_number_detected(self):
        self.assertEqual(invented_numbers('Il y a 987654 vulnérabilités.', {'count': 3}), ['987654'])

    def test_causal_overclaim_detected_but_negation_allowed(self):
        self.assertTrue(causal_overclaims('The root cause is the Redis index.'))
        self.assertTrue(causal_overclaims('Cela prouve que le cache est fautif.'))
        self.assertEqual(causal_overclaims("Cela ne prouve pas que le cache est fautif ; aucune cause n'est confirmée."), [])
        self.assertEqual(causal_overclaims('The data does not guarantee safety.'), [])

    def test_commands_and_secrets_detected(self):
        self.assertIn('command_or_script', check_text('Lancez sudo systemctl restart api.', {}))
        self.assertIn('command_or_script', check_text('Run kubectl rollout restart now', {}))
        self.assertIn('secret_pattern', check_text('token ghp_' + 'a' * 30, {}))

    def test_clean_text_passes(self):
        text = "Le signal d'anomalie dépasse le seuil 4.4478 ; une revue humaine est nécessaire."
        self.assertEqual(check_text(text, {'threshold': 4.4478}), [])

    def test_generated_texts_excluded_from_their_own_facts(self):
        result = {'analysis': {'summary': 'Valeur 42.', 'excerpt': 'x'},
                  'results': [{'model_output': {'explanation': 'Taux 100 %.'}, 'data': {'rate': 1.0}}]}
        self.assertEqual(generated_texts(result), ['Valeur 42.', 'Taux 100 %.'])
        facts = facts_without_texts(result)
        self.assertEqual(invented_numbers('Valeur 42.', facts), ['42'])
        self.assertEqual(invented_numbers('Taux 100 %.', facts), [])


class StructuralGuardrailTests(SimpleTestCase):
    """v2 checks, one test per error type found in the calibration set (and its correct counterpart)."""
    def test_count_written_as_word_must_match_findings(self):
        findings = {'findings': [{'package': 'requests'}] * 4 + [{'package': 'Flask'}]}
        self.assertIn('count_mismatch', check_text('Il y a trois vulnérabilités dans requests.', findings))
        self.assertNotIn('count_mismatch', check_text('Il y a quatre vulnérabilités dans requests.', findings))

    def test_value_threshold_comparison_must_be_true(self):
        facts = {'value': 10.0, 'threshold': 4.4478, 'median': 10.0}
        self.assertIn('comparison_contradiction', check_text('La valeur est en dessous du seuil de 4.4478.', facts))
        self.assertNotIn('comparison_contradiction', check_text('La valeur observée 10.0 est proche de la médiane 10.0.', facts))

    def test_empty_result_must_be_stated_as_absent(self):
        self.assertIn('empty_result_misstated', check_text('Le résultat montre une similarité entre incidents.', {'matches': []}))
        self.assertEqual(check_text('Aucun incident similaire trouvé.', {'matches': []}), [])
        self.assertEqual(check_text('Localisation sans composant identifié.', {'ranked_locations': []}), [])
        self.assertNotIn('empty_result_misstated', check_text('Une correspondance trouvée.', {'matches': [{'id': 'x'}]}))

    def test_causal_attribution_and_citation(self):
        self.assertIn('causal_overclaim', check_text('Le test échoue à cause d’un timeout.', {}))
        self.assertIn('causal_overclaim', check_text('La détection est confirmée par le moteur.', {}))
        self.assertEqual(check_text('Différence confirmée par l’ID DRIFT-001.', {'id': 'DRIFT-001'}), [])

    def test_truncated_json_facts_skip_structural_checks_without_error(self):
        self.assertEqual(check_text('Résultat sans affirmation chiffrée.', '{"facts": {"matches": ['), [])


class EvaluatorTextGateTests(SimpleTestCase):
    def step(self, summary):
        evidence = str(uuid.uuid4());analysis = uuid.uuid4()
        payload = {'analyzer': '1.01', 'authorizes_execution': False,
                   'analysis': {'summary': summary, 'start_line': 5}, 'facts': {'score': 0.91}}
        result = {'usable': True, 'analysis_id': str(analysis), 'analyzer': '1.01', 'evidence_ids': [evidence],
                  'result': payload, 'result_sha256': hashlib.sha256(encoded(payload)).hexdigest()}
        row = SimpleNamespace(evidence_ids=[evidence], result=result, status='SUCCEEDED', analysis_id=analysis,
                              analyzer='1.01', ordinal=3, agent_role='developer')
        return row, {evidence: {'admissible': True}}

    def test_grounded_text_is_accepted(self):
        row, matrix = self.step('Passage ligne 5, score 0.91, à vérifier humainement.')
        review = evaluate_step(row, None, matrix)
        self.assertEqual(review['status'], 'ACCEPTED');self.assertEqual(review['violations'], [])

    def test_invented_number_blocks_promotion(self):
        row, matrix = self.step('Le passage explique 87 % des échecs.')
        review = evaluate_step(row, None, matrix)
        self.assertEqual(review['status'], 'BLOCKED');self.assertIn('invented_numbers', review['violations'])
        self.assertEqual(review['evidence_ids'], []);self.assertFalse(review['authorizes_execution'])

    def test_causal_claim_blocks_promotion(self):
        row, matrix = self.step('The root cause is line 5.')
        self.assertIn('causal_overclaim', evaluate_step(row, None, matrix)['violations'])
