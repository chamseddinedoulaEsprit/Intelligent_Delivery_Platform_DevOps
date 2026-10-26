from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from workflow.models import Project, Repository, Commit


class ModelTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.project = Project.objects.create(name='Fixture', slug='fixture', owner_key='a' * 64)

    def repository(self, project=None, **extra):
        values = dict(project=project or self.project, name='fixture', kind='REAL', canonical_path=str(self.root))
        values.update(extra)
        return Repository.objects.create(**values)

    def commit(self, repo=None, sha='1' * 40, **extra):
        values = dict(repository=repo or self.repository(), sha=sha, author_name='Fixture', author_email='f@example.invalid',
                      committer_name='Fixture', committer_email='f@example.invalid',
                      authored_at=datetime(2001, 1, 1, tzinfo=timezone.utc), committed_at=datetime(2001, 1, 1, tzinfo=timezone.utc),
                      message='fixture', metadata_sha256='a' * 64)
        values.update(extra)
        return Commit.objects.create(**values)

    def test_owner_required_and_exclusive(self):
        with self.assertRaises(ValidationError):
            Project.objects.create(name='Missing', slug='missing')
        user = get_user_model().objects.create(username='fixture')
        with self.assertRaises(ValidationError):
            Project.objects.create(name='Both', slug='both', owner_user=user, owner_key='a' * 64)
        self.assertIsNotNone(Project.objects.create(name='User', slug='user', owner_user=user).pk)

    def test_owner_constraint_is_enforced_by_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Project.objects.bulk_create([Project(name='Missing', slug='missing')])

    def test_slug_unique_per_owner(self):
        with self.assertRaises(ValidationError):
            Project.objects.create(name='Duplicate', slug='fixture', owner_key='a' * 64)
        Project.objects.create(name='Other', slug='fixture', owner_key='b' * 64)

    def test_path_hash_not_controlled_by_caller_and_globally_unique(self):
        repo = self.repository(path_key='0' * 64)
        self.assertNotEqual(repo.path_key, '0' * 64)
        other = Project.objects.create(name='Other', slug='other', owner_key='b' * 64)
        with self.assertRaises(ValidationError):
            self.repository(other)

    def test_repository_identity_is_immutable(self):
        repo = self.repository()
        repo.kind = 'SIMULATION'
        with self.assertRaises(ValidationError):
            repo.save()

    def test_manifest_path_and_hash_must_match(self):
        for values in ({'manifest_path': '../secret'}, {'manifest_path': 'ci.json'}, {'manifest_sha256': 'a' * 64}):
            with self.subTest(values=values), self.assertRaises(ValidationError):
                self.repository(**values)

    def test_commit_uniqueness_and_immutable_metadata(self):
        commit = self.commit()
        with self.assertRaises(ValidationError):
            self.commit(repo=commit.repository)
        commit.message = 'changed'
        with self.assertRaises(ValidationError):
            commit.save()

    def test_correction_must_be_other_commit_in_same_repository(self):
        commit = self.commit()
        commit.corrects_commit = commit
        with self.assertRaises(ValidationError):
            commit.save()
        other_path = self.root / 'other'
        other_path.mkdir()
        other = self.repository(canonical_path=str(other_path), name='other')
        other_commit = self.commit(repo=other, sha='2' * 40)
        commit.corrects_commit = other_commit
        with self.assertRaises(ValidationError):
            commit.save()
        fix = self.commit(repo=commit.repository, sha='3' * 40, corrects_commit=commit)
        self.assertEqual(fix.corrects_commit_id, commit.id)

    def test_protected_repository_and_project(self):
        commit = self.commit()
        with self.assertRaises(ProtectedError):
            commit.repository.delete()
        with self.assertRaises(ProtectedError):
            self.project.delete()
