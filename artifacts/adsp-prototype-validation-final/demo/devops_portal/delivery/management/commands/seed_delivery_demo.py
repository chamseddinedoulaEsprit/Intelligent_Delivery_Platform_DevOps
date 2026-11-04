"""Explicitly synthetic, fixed-identity Git fixtures, never production data."""
from pathlib import Path
import uuid
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from workflow.services.projects import create_project
from workflow.services.git_reader import register_repository, GitReader
from workflow.tests.fixtures import build_fixture, git


class Command(BaseCommand):
    help = 'Creates a NEW synthetic Git repository with healthy/regression/fixed commits; no pipeline is started.'
    def add_arguments(self, parser):
        parser.add_argument('--username', required=True)
    def handle(self, *args, **options):
        try:
            user = get_user_model().objects.get(username=options['username'], is_active=True)
        except get_user_model().DoesNotExist:
            raise CommandError('Create a Django account first; no shared account is provisioned.') from None
        root = settings.RUNTIME / 'simulations'
        # No caller-controlled path, no reuse/cleanup of an existing directory.
        for part in (root, *root.parents):
            if part.exists() and (part.is_symlink() or getattr(part, 'is_junction', lambda: False)()):
                raise CommandError('Simulation root links refused.')
        root.mkdir(exist_ok=True)
        unique = uuid.uuid4().hex
        path = root / ('delivery-' + unique)
        first, second = build_fixture(path)
        (path / 'app.py').write_bytes(b'def add(a, b):\n    return sum((a, b))\n')
        git(path, 'add', '--', 'app.py')
        git(path, 'commit', '-m', 'fixed')
        project = create_project(user, name='Simulation CI — succès, régression, correction', slug='simulation-' + unique,
            description='Dépôt synthétique. Tests exécutables limités à la fixture approuvée. Aucune donnée de production.')
        repo = register_repository(project=project, name='CI demonstration', path=path, kind='SIMULATION', default_branch='main')
        GitReader(repo.pk, project_id=project.pk).import_commits(limit=3)
        self.stdout.write('Synthetic project created: ' + str(project.pk))
        self.stdout.write('Repository: ' + str(repo.pk) + ' (3 commits; no execution)')
