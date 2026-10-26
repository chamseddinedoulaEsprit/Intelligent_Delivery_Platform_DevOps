import json
from pathlib import Path
import shutil
import subprocess
import unittest
from model_workflow.selected_portfolio import SELECTED, attach_catalog


class DropdownTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node is not installed; no installation performed')
    def test_all_scenario_selections_offline(self):
        rows = attach_catalog([{'id': idea, 'alias': 'demo-model', 'presentation': {'functionality': 'Demo', 'limits': 'Prototype'}} for idea in SELECTED])
        payload = {'rows': rows, 'script': Path('model_workflow/selected_dashboard.js').read_text(encoding='utf-8')}
        harness = Path('tests_selected_presentation/test_dropdown.js').read_text(encoding='utf-8')
        result = subprocess.run(['node', '-e', harness], input=json.dumps(payload), text=True, encoding='utf-8', capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('48 scenario selections', result.stdout)


if __name__ == '__main__':
    unittest.main()
