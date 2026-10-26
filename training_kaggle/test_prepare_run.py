import json
import tempfile
import unittest
from pathlib import Path

from training_kaggle.prepare_run import prepare


class SubmissionTests(unittest.TestCase):
    def test_no_silent_fictional_training(self):
        with self.assertRaisesRegex(ValueError, 'Reviewed training'):
            prepare('unused')

    def test_smoke_private_and_explicit(self):
        with tempfile.TemporaryDirectory() as root:
            folder = prepare(Path(root)/'submission', lab_smoke=True)
            metadata = json.loads((folder/'kernel-metadata.json').read_text())
            notebook = json.loads((folder/'IDP_QLORA_KAGGLE.ipynb').read_text(encoding='utf-8'))
            source = '\n'.join(''.join(c['source']) for c in notebook['cells'])
            self.assertTrue(metadata['is_private'])
            self.assertIn('LAB_SMOKE = True', source)
            self.assertEqual(metadata['dataset_sources'], [])
            self.assertNotIn('KGAT_', source)
            with self.assertRaises(FileExistsError):
                prepare(folder, lab_smoke=True)


if __name__ == '__main__':
    unittest.main()
