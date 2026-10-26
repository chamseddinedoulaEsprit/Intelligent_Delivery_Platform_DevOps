import copy
import json
import tempfile
import unittest
from pathlib import Path
from training_kaggle.train_qlora import inspect_splits, encode


class Contracts(unittest.TestCase):
    def rows(self):
        p = Path(__file__).resolve().parents[1]/'docs/EXEMPLES_CONVERSATIONS_16_20261008.jsonl'
        return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()][:6]

    def write(self, root, rows):
        for idx, split in enumerate(('train', 'validation', 'test')):
            Path(root, split+'.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows[idx*2:idx*2+2]))

    def test_fixtures_rejected_by_default(self):
        with tempfile.TemporaryDirectory() as root:
            self.write(root, self.rows())
            with self.assertRaisesRegex(ValueError, 'Real reviewed'): inspect_splits(root)
            self.assertEqual(len(inspect_splits(root, True)['test']), 2)

    def test_family_leakage_rejected(self):
        rows = self.rows(); rows[2]['family_id'] = rows[0]['family_id']
        with tempfile.TemporaryDirectory() as root:
            self.write(root, rows)
            with self.assertRaisesRegex(ValueError, 'Family leakage'): inspect_splits(root, True)

    def test_future_input_rejected(self):
        rows = self.rows(); rows[0]['available_at'] = '2027-01-01T00:00:00Z'
        with tempfile.TemporaryDirectory() as root:
            self.write(root, rows)
            with self.assertRaisesRegex(ValueError, 'Future input'): inspect_splits(root, True)

    def test_mask_and_overlength(self):
        class Tokenizer:
            def apply_chat_template(self, messages, **kwargs):
                return [1, 2, 3] if len(messages) == 2 else [1, 2, 3, 4, 5]
        row = self.rows()[0]
        self.assertEqual(encode(row, Tokenizer(), 10)['labels'], [-100, -100, -100, 4, 5])
        with self.assertRaisesRegex(ValueError, 'exceeds token'): encode(row, Tokenizer(), 4)


if __name__ == '__main__': unittest.main()
