import json
import tempfile
import subprocess
import sys
import unittest
from pathlib import Path

from training_kaggle.prepare_profile107_export import build


class Export107Tests(unittest.TestCase):
    def test_fresh_interpreters_and_generated_merge_script(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = build(root/'package')
            nb = json.loads((package/'conversion.ipynb').read_text(encoding='utf-8'))
            for i, cell in enumerate(nb['cells']):
                if cell['cell_type'] == 'code':
                    compile(''.join(cell['source']), str(i), 'exec')
            environment = ''.join(nb['cells'][3]['source'])
            self.assertIn("'-m', 'venv'", environment)
            self.assertNotIn('--system-site-packages', environment)
            self.assertIn("'--without-pip'", environment)
            self.assertIn("'-m', 'pip', '--python', str(ENV_DIR)", environment)
            self.assertIn('from transformers.generation import GenerationMixin', environment)
            self.assertIn("run_cmd('imports_preflight'", environment)
            (root/'merged').mkdir()
            (root/'merged/config.json').write_text('{}')
            calls = []
            scope = {'Path': Path, 'WORK': root, 'BASE_MODEL': 'pinned-base', 'BASE_REVISION': 'pinned-revision',
                'ADAPTER_DIR': root/'adapter', 'EXPECTED_ADAPTER': {}, 'ENV_PYTHON': 'venv-python',
                'run_cmd': lambda *a, **kw: calls.append((a, kw))}
            exec(''.join(nb['cells'][4]['source']), scope)
            merge = (root/'merge_adapter.py').read_text(encoding='utf-8')
            compile(merge, '<generated merge>', 'exec')
            self.assertEqual(calls[0][0][1][:2], ['venv-python', '-I'])
            self.assertIn('merge_and_unload(safe_merge=True)', merge)
            convert = ''.join(nb['cells'][5]['source'])
            self.assertIn('transformers==4.57.6', convert)
            self.assertIn('[ENV_PYTHON, str(repo / "convert_hf_to_gguf.py")', convert)
            self.assertNotIn('[sys.executable, str(repo / "convert_hf_to_gguf.py")', convert)
            previous = json.loads(Path('training_kaggle/submission-profile107-gguf-v1-20261012/PREPARATION.json').read_text())
            current = json.loads((package/'PREPARATION.json').read_text())
            self.assertEqual(previous['base_revision'], current['base_revision'])
            self.assertEqual(previous['adapter_sha256'], current['adapter_sha256'])

    def test_environment_creation_and_pip_management_without_ensurepip(self):
        # Actually create an empty environment, then ask the host pip to manage
        # it. No network, package downloads or model loading needed.
        with tempfile.TemporaryDirectory() as folder:
            environment = Path(folder)/'env'
            subprocess.run([sys.executable, '-m', 'venv', '--without-pip', str(environment)],
                           check=True, capture_output=True, text=True)
            probe = subprocess.run([sys.executable, '-m', 'pip', '--python', str(environment),
                'list', '--format=json', '--disable-pip-version-check'],
                check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(probe.stdout), [])


if __name__ == '__main__':
    unittest.main()
