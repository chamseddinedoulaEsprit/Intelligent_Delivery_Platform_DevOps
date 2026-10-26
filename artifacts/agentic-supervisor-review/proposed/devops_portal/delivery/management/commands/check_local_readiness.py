"""Local checks only: no token, submission, migration or replay of a job."""
from datetime import timedelta
import json
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, HTTPRedirectHandler, build_opener

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone
from console.models import WorkflowRun
from delivery.models import ExecutionTicket


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def backend_health(url):
    parsed = urlsplit(url)
    if (parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1', 'localhost', '::1')
            or parsed.username or parsed.password or parsed.path not in ('', '/') or parsed.query or parsed.fragment):
        return 'unsupported_local_url'
    try:
        opener = build_opener(ProxyHandler({}), NoRedirect())
        with opener.open(url.rstrip('/') + '/health/live', timeout=4) as response:
            if response.geturl() != url.rstrip('/') + '/health/live':
                return 'unexpected_redirect'
            data = json.loads(response.read(4096))
            return 'alive' if response.status == 200 and data.get('status') == 'alive' else 'unexpected_response'
    except Exception:
        return 'unavailable'


class Command(BaseCommand):
    help = 'Read local readiness without credentials, migrations or replaying work.'

    def add_arguments(self, parser):
        parser.add_argument('--network', action='store_true', help='GET local 8005 health only, no token.')

    def handle(self, *args, **options):
        executor = MigrationExecutor(connection)
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
        report = {'scope': 'local_windows_demo', 'prototype': True, 'pending_migrations': len(plan),
                  'network_checked': options['network'], 'backend': 'not_checked',
                  'authorization': 'personal_session_not_inspected', 'worker_process_liveness': 'not_checked'}
        if plan:
            self.stdout.write(json.dumps(report))
            raise CommandError('Pending migrations: review separately; none applied.')
        cutoff = timezone.now() - timedelta(minutes=15)
        report['old_simulation_tickets'] = ExecutionTicket.objects.filter(status__in=('QUEUED', 'RUNNING'), updated_at__lt=cutoff).count()
        report['old_analysis_runs'] = WorkflowRun.objects.filter(state__in=('planning', 'queued', 'running'), created__lt=cutoff).count()
        if options['network']:
            report['backend'] = backend_health(settings.IDP_API)
        self.stdout.write(json.dumps(report, sort_keys=True))
        if (options['network'] and report['backend'] != 'alive') or report['old_simulation_tickets'] or report['old_analysis_runs']:
            raise CommandError('Local checks need attention. Inspect workers/existing runs; never replay an ambiguous POST.')
