import json
import unittest
from pathlib import Path
from model_workflow.selected_portfolio import SELECTED, attach_catalog, scenarios
from delivery_agents.catalog import SPECS


class SelectedPortfolioTests(unittest.TestCase):
    def test_exactly_sixteen_selected(self):
        self.assertEqual(SELECTED, ('1.01', '1.02', '1.04', '1.07', '2.01', '2.02', '2.03', '2.08', '3.03', '3.04', '3.05', '3.06', '4.02', '4.03', '4.04', '4.09'))

    def test_catalog_excludes_all_backups(self):
        rows = attach_catalog([{'id': idea} for idea in SPECS])
        self.assertEqual({r['id'] for r in rows}, set(SELECTED))
        self.assertEqual(len(rows), 16)
        self.assertEqual(sum(len(r['scenarios']) for r in rows), 48)

    def test_scenarios_distinct_json_and_explicit_provenance(self):
        for idea in SELECTED:
            with self.subTest(idea=idea):
                examples = scenarios(idea)
                self.assertEqual(len({e['id'] for e in examples}), 3)
                self.assertEqual(len({json.dumps(e['input'], sort_keys=True) for e in examples}), 3)
                for entry in examples:
                    self.assertTrue(entry['not_training_data'])
                    self.assertTrue(entry['not_performance_evaluation'])
                    self.assertTrue(entry['provenance'])
                    self.assertIsInstance(entry['input'], dict)
                    json.dumps(entry, allow_nan=False)

    def test_scenario_mutation_does_not_pollute_other_requests(self):
        first = scenarios('1.04')
        first[0]['input']['test_attempts'].clear()
        self.assertEqual(len(scenarios('1.04')[0]['input']['test_attempts']), 3)

    def test_backups_have_no_scenarios(self):
        for idea in set(SPECS) - set(SELECTED):
            with self.assertRaises(ValueError):
                scenarios(idea)

    def test_coverage_needs_real_user_data(self):
        for entry in scenarios('3.06'):
            self.assertEqual(entry['provenance'], 'requires_real_user_coverage')

    def test_ui_single_selector_and_no_thirty_one_suite(self):
        html = Path('model_workflow/selected_dashboard.html').read_text(encoding='utf-8')
        script = Path('model_workflow/selected_dashboard.js').read_text(encoding='utf-8')
        self.assertIn('id="scenario"', html)
        self.assertIn('id="idea"', html)
        self.assertIn('/analysis/assets/selected-dashboard.js', html)
        self.assertNotIn('31 modèles', html)
        self.assertNotIn('suite: true', script)
        self.assertNotIn('localStorage', script)
        self.assertNotIn('innerHTML', script)


if __name__ == '__main__':
    unittest.main()
