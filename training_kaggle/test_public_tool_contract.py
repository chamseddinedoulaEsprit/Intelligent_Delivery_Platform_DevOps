import copy
import json
import sys
import unittest
import ast
import base64
import tempfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'local-tools/iac-parser'))
from training_kaggle.profile_campaign import admit
from training_kaggle.public_tool_contract import validate_row

DATA = Path(__file__).resolve().parent / 'datasets/selected-next-public-v3-20261012'


class PublicSourceContractTests(unittest.TestCase):
    def test_profile305_contract_v2_requires_non_null_next_check(self):
        directory = DATA.parents[1] / 'datasets/profile305-contract-v2-20261012'
        for split in ('train', 'validation', 'test'):
            for line in (directory / (split + '.jsonl')).read_text(encoding='utf-8').splitlines():
                row = json.loads(line)
                answer = json.loads(row['messages'][-1]['content'])
                self.assertEqual(row['contract_revision'], 'profile305-format-v2')
                self.assertIsInstance(answer['next_check'], str)
                self.assertTrue(answer['next_check'].strip())
                self.assertIn('jamais null', row['messages'][0]['content'])
                validate_row(row, directory)

    def test_packaged_notebooks_replay_without_network_or_model(self):
        from training_kaggle.train_profile_qlora import inspect
        for profile in ('3.05', '4.04'):
            package = DATA.parents[1] / ('submission-profile-' + profile.replace('.', '-') + '-public-v1-20261012')
            nb = json.loads((package / 'training.ipynb').read_text(encoding='utf-8'))
            tree = ast.parse(''.join(nb['cells'][1]['source']))
            blob = next(node.args[0].value for node in ast.walk(tree)
                        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr == 'b64decode' and isinstance(node.args[0], ast.Constant))
            files = json.loads(zlib.decompress(base64.b64decode(blob)))
            with tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                for name, content in files.items():
                    path = root / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(base64.b64decode(content))
                cfg, parts = inspect(root)
                self.assertEqual(cfg['profile_id'], profile)
                self.assertTrue(all(parts.values()))
            for cell in nb['cells']:
                if cell['cell_type'] == 'code':
                    compile(''.join(cell['source']), '<packaged training>', 'exec')

    def test_sources_replay_and_partition(self):
        for profile in ('3.05', '4.04'):
            parts = admit(DATA / profile, profile, benchmark='public_tool_source')
            self.assertTrue(all(parts.values()))
            self.assertTrue(all(row['training_approved'] is False for rows in parts.values() for row in rows))
            if profile == '4.04':
                projects = [{row['repository_id'] for row in rows} for rows in parts.values()]
                self.assertTrue(all(not left & right for i, left in enumerate(projects) for right in projects[i+1:]))

    def test_rejects_forged_result_hash_partition_and_human_approval(self):
        for profile in ('3.05', '4.04'):
            source = json.loads((DATA / profile / 'train.jsonl').read_text(encoding='utf-8').splitlines()[0])
            for mode in ('result', 'hash', 'partition', 'approval'):
                row = copy.deepcopy(source)
                if mode == 'result':
                    context = json.loads(row['messages'][1]['content'])
                    context['computed']['decision'] = 'fabricated'
                    row['messages'][1]['content'] = json.dumps(context)
                elif mode == 'hash':
                    row['source_sha256'] = '0' * 64
                elif mode == 'partition':
                    row['split'] = 'test'
                else:
                    row['training_approved'] = True
                with self.subTest(profile=profile, mode=mode), self.assertRaises(ValueError):
                    validate_row(row, DATA / profile)


if __name__ == '__main__':
    unittest.main()
