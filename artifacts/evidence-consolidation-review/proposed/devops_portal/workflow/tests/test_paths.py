from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from workflow.services.git_reader import _validated_path, GitReadError, GitBudgetExceeded


class PathBoundaryTests(TestCase):
    def test_symlink_rejection_before_git_even_without_os_link_privilege(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            repo = root / 'repo'
            (repo / '.git').mkdir(parents=True)
            original = Path.is_symlink
            def linked(path):
                return path == repo or original(path)
            with patch.object(Path, 'is_symlink', linked), self.assertRaises(GitReadError):
                _validated_path(repo, (root,))

    def test_metadata_inspection_is_bounded(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            repo = root / 'repo'
            (repo / '.git').mkdir(parents=True)
            (repo / '.git/config').write_bytes(b'')
            with patch('workflow.services.git_reader.time.monotonic', side_effect=[0, 10]), self.assertRaises(GitBudgetExceeded):
                _validated_path(repo, (root,))
