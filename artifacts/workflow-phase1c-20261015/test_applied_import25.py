"""Extra requested 25-commit check; real applied app, temporary Git fixture only."""
from pathlib import Path
from unittest.mock import patch

from workflow.tests.test_portal import PortalTests
from workflow.tests.fixtures import git, snapshot
from workflow.models import Commit
import workflow.views

ROOT = Path(__file__).resolve().parents[2]


class AppliedImport25Tests(PortalTests):
    def test_exact_25_commit_import_and_over_100_rejected(self):
        self.assertEqual(Path(workflow.views.__file__).resolve(),
                         ROOT / 'devops_portal/workflow/views.py')
        repository = self.register()
        for index in range(24):
            git(self.path, 'commit', '--allow-empty', '-m', 'explicit 25-limit fixture ' + str(index))
        # There are 26 genuine fixture commits: a request for 25 must leave one out.
        before = snapshot(self.path)
        detail = self.client.get(self.url('repository_detail', self.project, repository))
        self.assertEqual(detail.context['form']['limit'].value(), 25)
        response = self.client.post(self.url('repository_import', self.project, repository), {'limit': 25})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Commit.objects.filter(repository=repository).count(), 25)
        self.assertTrue(response.context['has_more'])
        self.assertEqual(len(response.context['commits']), 25)
        with patch('workflow.services.portal._PublicMetadataReader') as reader:
            response = self.client.post(self.url('repository_import', self.project, repository), {'limit': 101})
            self.assertEqual(response.status_code, 400)
            reader.assert_not_called()
        self.assertEqual(Commit.objects.filter(repository=repository).count(), 25)
        self.assertEqual(snapshot(self.path), before)
