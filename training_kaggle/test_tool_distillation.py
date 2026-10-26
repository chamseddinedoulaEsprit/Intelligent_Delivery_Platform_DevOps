import json
import tempfile
import unittest
from pathlib import Path
from training_kaggle.train_qlora import inspect_splits


class DistillationTests(unittest.TestCase):
    def test_synthetic_is_explicit_and_tool_target_checked(self):
        source=Path(__file__).resolve().parent/'datasets/tool-distillation-v1'
        with self.assertRaisesRegex(ValueError,'Real reviewed'):
            inspect_splits(source)
        parts=inspect_splits(source,tool_distillation=True)
        self.assertEqual(len({r['idea_id'] for r in parts['train']}),16)
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)
            for split in parts:
                (target/(split+'.jsonl')).write_bytes((source/(split+'.jsonl')).read_bytes())
            row=parts['train'][0]
            answer=json.loads(row['messages'][-1]['content']);answer['decision']='invented'
            row['messages'][-1]['content']=json.dumps(answer)
            (target/'train.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in parts['train']),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'differs'):
                inspect_splits(target,tool_distillation=True)


if __name__=='__main__':unittest.main()
