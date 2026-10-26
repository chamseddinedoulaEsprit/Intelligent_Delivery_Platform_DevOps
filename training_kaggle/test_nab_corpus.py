import copy
import json
import unittest
from pathlib import Path

from training_kaggle.nab_corpus_contract import validate_row
from training_kaggle.profile_campaign import admit
from training_kaggle.train_qlora import inspect_splits

DATA = Path(__file__).resolve().parent / 'datasets/selected-403-nab-v1-20261012'


class NabCorpusTests(unittest.TestCase):
    def test_replays_real_measurements_and_keeps_metric_families_separate(self):
        parts = admit(DATA, '4.03', benchmark='nab_observed_tool')
        self.assertEqual({s: len(r) for s, r in parts.items()}, {'train': 128, 'validation': 32, 'test': 32})
        groups = [{r['partition_group_id'] for r in rows} for rows in parts.values()]
        self.assertTrue(all(not a & b for i, a in enumerate(groups) for b in groups[i+1:]))
        self.assertEqual({r['repository_id'] for rows in parts.values() for r in rows}, {'numenta/NAB'})
        with self.assertRaises(ValueError):
            inspect_splits(DATA)

    def test_rejects_changed_result_synthetic_claim_and_wrong_split(self):
        original = json.loads((DATA / 'train.jsonl').read_text(encoding='utf-8').splitlines()[0])
        for mode in ('result', 'synthetic', 'split', 'source'):
            row = copy.deepcopy(original)
            if mode == 'result':
                context = json.loads(row['messages'][1]['content'])
                context['computed']['data']['median'] += 1
                row['messages'][1]['content'] = json.dumps(context)
            elif mode == 'synthetic':
                row['synthetic'] = True
            elif mode == 'split':
                row['split'] = 'test'
            else:
                row['source_sha256'] = '0' * 64
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                validate_row(row, DATA)


if __name__ == '__main__':
    unittest.main()
