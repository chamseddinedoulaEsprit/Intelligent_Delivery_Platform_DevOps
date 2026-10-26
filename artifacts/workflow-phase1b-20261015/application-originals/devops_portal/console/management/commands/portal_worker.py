import time
from django.core.management.base import BaseCommand
from django.contrib.sessions.models import Session
from console.models import WorkflowRun
from console.services import Backend, build_plan, audit
from console.worker_lock import worker_lock

class Command(BaseCommand):
    help = 'Single advisory worker. Run exactly one instance; interrupted jobs are not resubmitted.'

    def add_arguments(self, parser):
        parser.add_argument('--once', action='store_true')

    def handle(self, *args, **options):
        with worker_lock():
            self.work(options)

    def work(self, options):
        while True:
            item = WorkflowRun.objects.filter(state__in=['planning', 'queued']).order_by('created').first()
            if item:
                if item.state == 'planning':
                    item.plan = build_plan(item.stage, item.intent, item.inputs)
                    item.state = 'planned'
                    item.save()
                    audit(item)
                else:
                    item.state = 'running'
                    item.save()
                    try:
                        token = None
                        from django.utils import timezone
                        for session in Session.objects.filter(expire_date__gt=timezone.now()):
                            data = session.get_decoded()
                            if data.get('owner') == item.owner:
                                token = data.get('backend_token')
                                break
                        if not token:
                            raise ValueError('authentication_expired')
                        backend = Backend(token)
                        for idea in item.plan['analyzers']:
                            try:
                                job = backend.submit(idea, item.inputs[idea])
                                item.results[idea] = {'job_id': job['job_id'], 'state': 'submitted'}
                                item.save()
                                deadline = time.monotonic() + 600
                                while time.monotonic() < deadline:
                                    time.sleep(2)
                                    try:
                                        result = backend.request('GET', '/api/jobs/' + str(job['job_id']))
                                    except Exception as exc:
                                        if getattr(getattr(exc, 'response', None), 'status_code', None) == 429:
                                            time.sleep(10)
                                            continue
                                        raise
                                    if result.get('state') in ('completed', 'failed', 'cancelled'):
                                        item.results[idea] = result
                                        break
                                else:
                                    item.results[idea]['state'] = 'timeout_check_existing_job'
                            except Exception as exc:
                                item.results.setdefault(idea, {})['error'] = type(exc).__name__
                            item.save()
                            audit(item)
                        item.state = 'completed'
                    except Exception as exc:
                        item.results['worker_error'] = type(exc).__name__
                        item.state = 'error'
                    item.save()
                    audit(item)
            if options['once']:
                return
            time.sleep(1)
