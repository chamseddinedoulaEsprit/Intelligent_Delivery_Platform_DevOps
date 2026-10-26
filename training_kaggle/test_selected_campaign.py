import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from training_kaggle.run_selected_campaign import audit_entry, run


ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / 'training_kaggle/selected-campaign-registry-20261012.json'


class SelectedCampaignTests(unittest.TestCase):
    def test_registered_submission_is_not_duplicated_and_missing_data_never_uploaded(self):
        with tempfile.TemporaryDirectory() as directory, patch('training_kaggle.run_selected_campaign.submit') as submit:
            report = run(REGISTRY, Path(directory) / 'report', ROOT, submit_ready=True)
            submit.assert_not_called()
            self.assertEqual(len(report['profiles']), 16)
            self.assertEqual(sum(r['status'] == 'blocked' for r in report['profiles']), 15)
            submitted = [r for r in report['profiles'] if r['status'] == 'already_submitted_do_not_duplicate']
            self.assertEqual([r['profile_id'] for r in submitted], ['1.07'])

    def test_modified_token_report_is_rejected_before_submission(self):
        entry = next(e for e in json.loads(REGISTRY.read_text(encoding='utf-8'))['profiles'] if e['profile_id'] == '1.07')
        with tempfile.TemporaryDirectory(dir=ROOT / 'training_kaggle') as directory:
            path = Path(directory) / 'stale.json'
            measured = json.loads((ROOT / entry['token_preflight']).read_text(encoding='utf-8'))
            measured['data_sha256']['train'] = '0' * 64
            path.write_text(json.dumps(measured), encoding='utf-8')
            entry['token_preflight'] = str(path.relative_to(ROOT))
            with self.assertRaisesRegex(ValueError, 'Stale token report'):
                audit_entry(entry, ROOT)


if __name__ == '__main__':
    unittest.main()
