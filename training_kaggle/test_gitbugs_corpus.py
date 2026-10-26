import copy
import json
import tempfile
import unittest
from pathlib import Path

from training_kaggle.profile_campaign import admit
from training_kaggle.train_qlora import inspect_splits

DATA = Path(__file__).resolve().parent / 'datasets/selected-107-gitbugs-v2-20261012'


class GitBugsCorpusTests(unittest.TestCase):
    def test_real_link_benchmark_is_not_accepted_as_human_review(self):
        parts = admit(DATA, '1.07', benchmark='gitbugs_duplicate_links')
        self.assertEqual({s: len(r) for s, r in parts.items()}, {'train': 191, 'validation': 51, 'test': 64})
        projects = {s: {r['repository_id'] for r in rows} for s, rows in parts.items()}
        self.assertFalse(projects['train'] & projects['validation'])
        self.assertFalse(projects['train'] & projects['test'])
        self.assertFalse(projects['validation'] & projects['test'])
        with self.assertRaises(ValueError):
            inspect_splits(DATA)

    def test_unlinked_existing_candidate_cannot_become_a_target(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for split in ('train', 'validation', 'test'):
                (root / (split + '.jsonl')).write_bytes((DATA / (split + '.jsonl')).read_bytes())
            path = root / 'train.jsonl'
            rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
            row = rows[0]
            context = json.loads(row['messages'][1]['content'])
            false_positive = next(d['id'] for d in context['documents'] if d['id'] not in row['duplicate_candidate_ids'])
            row['duplicate_candidate_ids'] = [false_positive]
            target = json.loads(row['messages'][-1]['content'])
            target['evidence_ids'] = [false_positive]
            row['messages'][-1]['content'] = json.dumps(target)
            path.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'published duplicate link'):
                admit(root, '1.07', benchmark='gitbugs_duplicate_links')


if __name__ == '__main__':
    unittest.main()
