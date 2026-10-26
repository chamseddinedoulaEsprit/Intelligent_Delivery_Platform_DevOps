"""Ownership services only; project/repository screens belong to phase 1C."""
from django.shortcuts import get_object_or_404
from console.identity import require_user
from workflow.models import Project


def owned_projects(user):
    return Project.objects.filter(owner_user=require_user(user), owner_key__isnull=True)


def get_owned_project(user, project_id):
    return get_object_or_404(owned_projects(user), pk=project_id)


def create_project(user, *, name, slug, description=''):
    # Caller cannot supply either owner field through this signature.
    return Project.objects.create(owner_user=require_user(user), owner_key=None,
                                  name=name, slug=slug, description=description)
