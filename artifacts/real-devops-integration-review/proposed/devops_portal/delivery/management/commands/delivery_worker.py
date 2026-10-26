import time
from django.core.management.base import BaseCommand
from delivery.services.workspace import work_once
from console.worker_lock import worker_lock


class Command(BaseCommand):
    help = 'Runs explicit simulation tickets only; does not submit backend analyses.'
    def add_arguments(self, parser):
        parser.add_argument('--once', action='store_true')
    def handle(self, *args, **options):
        with worker_lock('delivery-worker.lock'):
            while True:
                work_once()
                if options['once']:
                    return
                time.sleep(1)
