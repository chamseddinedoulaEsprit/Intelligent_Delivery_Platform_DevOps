import re
import time
from django.core.management.base import BaseCommand
from console.models import WorkflowRun
from console.services import Backend, BackendError, build_plan, audit
from console.authorization import AuthorizationUnavailable, run_token, release_run, safe_payload
from console.worker_lock import worker_lock


class Command(BaseCommand):
    help = 'Single advisory worker, explicit per-run authorization; legacy owners are not migrated.'

    def add_arguments(self, parser):
        parser.add_argument('--once', action='store_true')

    def handle(self, *args, **options):
        with worker_lock():
            self.work(options)

    def work(self, options):
        self.resume_interrupted()
        while True:
            item = WorkflowRun.objects.filter(owner__startswith='django:', state__in=['planning', 'queued']).order_by('created').first()
            if item:
                token = None
                try:
                    token = run_token(item)
                    Backend(token).catalog()
                    if item.state == 'planning':
                        binding = item.plan['access_context']
                        proposed = build_plan(item.stage, item.intent, item.inputs)
                        run_token(item)  # Logout/revocation during inference prevents a usable plan.
                        item.plan = safe_payload({**proposed, 'access_context': binding}, token)
                        item.state = 'planned'
                    else:
                        self.execute_analyses(item)
                except (AuthorizationUnavailable, BackendError) as exc:
                    item.results['access_error'] = str(exc)
                    item.state = 'completed_with_errors'
                    release_run(item)
                except Exception as exc:
                    item.results['worker_error'] = type(exc).__name__
                    item.state = 'completed_with_errors'
                    release_run(item)
                item.results = safe_payload(item.results, token)
                item.save()
                audit(item)
                self.sync_analyses(item)
            if options['once']:
                return
            time.sleep(1)

    @staticmethod
    def sync_analyses(item):
        """Copy the finished batch's results into the pipeline analyses (replaces the manual refresh button).

        Same local operation as the former "Actualiser les résultats"; no backend call. The WebSocket then
        pushes the new state to open pages. A failure here never stops the worker.
        """
        if item.state not in ('completed', 'completed_with_errors', 'failed', 'cancelled'):
            return
        try:
            from delivery.models import AnalysisRun
            from delivery.services.dispatch import sync_analysis
            for row in AnalysisRun.objects.filter(backend_run=item, status__in=('QUEUED', 'RUNNING')):
                sync_analysis(row)
        except Exception:
            pass

    def execute_analyses(self, item):
        item.state = 'running'
        item.save()
        had_errors = False
        aborted = False
        for idea in item.plan['analyzers']:
            if aborted:
                item.results[idea] = {'state': 'not_started', 'error': 'authorization_or_backend_unavailable'}
                continue
            token = None
            try:
                token = run_token(item)  # Exact session, user, generation and run; never another login session.
                backend = Backend(token)
                backend.catalog()
                item.results[idea] = {'state': 'submitting'}
                item.save()
                backend = Backend(run_token(item))  # Recheck after the network preflight.
                job = backend.submit(idea, item.inputs[idea])  # Single POST; 8005 enforces operator/admin.
                job_id = job.get('job_id')
                if not isinstance(job_id, str) or not re.fullmatch(r'[0-9a-f]{32}', job_id):
                    raise ValueError('invalid_backend_job_identifier')
                item.results[idea] = {'job_id': job_id, 'state': 'submitted'}
                item.save()
                had_errors |= self.wait_job(item, idea, job_id)
            except (AuthorizationUnavailable, BackendError) as exc:
                row = item.results.setdefault(idea, {})
                row['error'] = str(exc)
                row['state'] = 'check_existing_job' if row.get('job_id') else 'submission_not_confirmed'
                had_errors = aborted = True
            except Exception as exc:
                item.results.setdefault(idea, {})['error'] = type(exc).__name__
                had_errors = aborted = True
            item.results = safe_payload(item.results, token)
            item.save()
            audit(item)
        item.state = 'completed_with_errors' if had_errors else 'completed'
        release_run(item)

    @staticmethod
    def wait_job(item, idea, job_id):
        """Poll one submitted backend job (GET only) until it ends; store its result. Returns had_errors."""
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            time.sleep(2)
            token = run_token(item)
            try:
                result = Backend(token).request('GET', '/api/jobs/' + job_id)
            except BackendError as exc:
                if exc.status_code == 429:
                    time.sleep(10)
                    continue
                raise
            if result.get('state') in ('completed', 'failed', 'cancelled'):
                item.results[idea] = safe_payload(result, token)
                payload = result.get('result') or {}
                rejected = isinstance(payload, dict) and (payload.get('status') == 'error' or
                    any(row.get('status') == 'blocked' for row in payload.get('results', []) if isinstance(row, dict)))
                return result['state'] != 'completed' or rejected
        item.results[idea]['state'] = 'timeout_check_existing_job'
        return True

    def resume_interrupted(self):
        """A worker restart while a batch was 'running' left it orphaned: the loop only picks planning/queued
        batches, so its analyses stayed RUNNING and the Agent waited forever. Resume polling the jobs already
        submitted (GET only, never a second POST); an analysis never submitted is reported, not retried."""
        for item in WorkflowRun.objects.filter(owner__startswith='django:', state='running').order_by('created'):
            token, had_errors = None, False
            try:
                for idea in item.plan.get('analyzers', []):
                    entry = item.results.get(idea) or {}
                    job_id = entry.get('job_id') if isinstance(entry, dict) else None
                    if entry.get('state') == 'submitted' and isinstance(job_id, str) \
                            and re.fullmatch(r'[0-9a-f]{32}', job_id):
                        token = run_token(item)
                        had_errors |= self.wait_job(item, idea, job_id)
                    elif entry.get('state') in ('submitting', None) or not entry:
                        item.results[idea] = {**entry, 'state': 'interrupted_check_existing_job',
                                              'error': 'worker_restarted'}
                        had_errors = True
                    item.save()
            except (AuthorizationUnavailable, BackendError) as exc:
                item.results['access_error'] = str(exc)
                had_errors = True
            except Exception as exc:
                item.results['worker_error'] = type(exc).__name__
                had_errors = True
            item.results = safe_payload(item.results, token)
            item.state = 'completed_with_errors' if had_errors else 'completed'
            release_run(item)
            item.save()
            audit(item)
            self.sync_analyses(item)
