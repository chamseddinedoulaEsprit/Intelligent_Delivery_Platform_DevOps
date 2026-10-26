import json
import unittest
from pathlib import Path

from delivery_agents.operations import compute
from training_kaggle.build_tool_corpus import compact
from training_kaggle.profile_campaign import SELECTED, admit, sha


DATA = Path(__file__).resolve().parent / 'datasets/selected-15-contract-curriculum-v3-20261012'


class ContractCorpusTests(unittest.TestCase):
    def test_all_15_profiles_have_explicit_synthetic_targets_from_executed_tools(self):
        manifest = json.loads((DATA / 'campaign.json').read_text(encoding='utf-8'))
        self.assertEqual({p['profile_id'] for p in manifest['profiles']}, set(SELECTED) - {'1.07'})
        for profile in manifest['profiles']:
            folder = DATA / profile['profile_id']
            parts = admit(folder, profile['profile_id'], tool_distillation=True)
            for rows in parts.values():
                for row in rows:
                    self.assertIs(row['synthetic'], True)
                    self.assertIs(row['training_approved'], False)
                    self.assertTrue(row['related_templates_across_splits'])
            for line in (folder / 'scenario_inputs_and_tool_outputs.jsonl').read_text(encoding='utf-8').splitlines():
                audit = json.loads(line)
                measured = compute(profile['profile_id'], audit['input'])
                self.assertEqual(measured, audit['full_tool_output'])
                self.assertEqual(compact(measured), audit['model_visible_tool_output'])

    def test_frozen_corpus_and_source_fingerprints_match(self):
        for relative, expected in json.loads((DATA / 'SHA256.json').read_text(encoding='utf-8')).items():
            self.assertEqual(sha(DATA / relative), expected)


if __name__ == '__main__':
    unittest.main()
