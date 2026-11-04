"""Read-only import of the latest completed runs of one workflow (idempotent).

Usage: manage.py import_runs --user <username> --repository owner/repo --workflow-id <id> [--limit 5]
The GitHub token is read ONLY from the GH_T environment variable and is never printed or stored.
"""
import os
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from ci_integration.client import GitHub, CIError, positive, repository_name
from ci_integration.models import CIConnection
from ci_integration.services import import_attempt
from supervisor.auto_trigger import trigger_after_import


def latest_completed(client, workflow_id, limit):
    """Most recent completed attempts of one workflow, from the first page (bounded window)."""
    runs = client.get('/actions/runs?per_page=30&page=1').get('workflow_runs')
    if not isinstance(runs, list):
        raise CIError('invalid_ci_response')
    selected = []
    for run in runs:
        if isinstance(run, dict) and run.get('workflow_id') == workflow_id and run.get('status') == 'completed':
            selected.append((positive(run.get('id')), positive(run.get('run_attempt'))))
        if len(selected) == limit:
            break
    return selected


class Command(BaseCommand):
    help = 'Import the latest completed runs of a workflow, read-only and idempotent.'

    def add_arguments(self, parser):
        parser.add_argument('--user', required=True)
        parser.add_argument('--repository', required=True)
        parser.add_argument('--workflow-id', type=int, required=True)
        parser.add_argument('--limit', type=int, default=5)

    def handle(self, *args, **options):
        if not 1 <= options['limit'] <= 10:
            raise CommandError('limit must be between 1 and 10')
        token = os.environ.get('GH_T', '')
        user = get_user_model().objects.get(username=options['user'])
        name = repository_name(options['repository'])
        link = CIConnection.objects.filter(remote_name=name, repository__project__owner_user=user).first()
        if link is None:
            raise CommandError('no connection for this user and repository; bind it first')
        try:
            # A fresh client per call: each one has its own 90 s / 32-request budget.
            targets = latest_completed(GitHub(name, token=token), positive(options['workflow_id']), options['limit'])
        except CIError as exc:
            raise CommandError('listing refused: ' + str(exc)) from None
        except Exception as exc:
            raise CommandError('listing refused: ' + type(exc).__name__) from None
        imported = 0
        for run_id, attempt in targets:
            try:
                row = import_attempt(user, link.pk, run_id, attempt, client=GitHub(name, token=token))
                codes = sorted({i.get('code') for i in row.receipt.get('issues', [])})
                self.stdout.write(f'run {run_id} attempt {attempt}: {row.pipeline.status} issues={codes}')
                planned = trigger_after_import(user, row.pipeline)
                if planned is not None:
                    self.stdout.write(f'  agent plan prepared (waiting for human authorization): investigation {planned.pk}')
                imported += 1
            except CIError as exc:
                self.stdout.write(f'run {run_id} attempt {attempt}: refused ({exc})')
            except Exception as exc:  # Never echo messages that could carry request details.
                self.stdout.write(f'run {run_id} attempt {attempt}: refused ({type(exc).__name__})')
        self.stdout.write(f'{imported}/{len(targets)} attempts imported or already present')
