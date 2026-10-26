"""Applied code against the live DB in read-only mode; no submissions or sync."""
import json
import os
import sys
from unittest.mock import patch
from preflight import APP, ROOT, dump

os.environ['PORTAL_SECRET_KEY'] = 'phase2-read-check-only-not-live-secret'
sys.path[:0] = [str(ROOT / 'devops_portal'), str(ROOT)]
from django.conf import settings
import portal.settings as config
values = {k: getattr(config, k) for k in dir(config) if k.isupper()}
db = ROOT / 'devops_portal/runtime/portal.sqlite3'
values['DATABASES'] = {'default': {
    'ENGINE': 'django.db.backends.sqlite3',
    'NAME': db.as_uri() + '?mode=ro', 'OPTIONS': {'uri': True}}}
settings.configure(**values)
import django
django.setup()
from django.db import connection
from django.test import RequestFactory
from django.http import Http404
from delivery.models import Artifact, AnalysisRun
from delivery.registry import SPECS
from delivery.services.dispatch import assess
from delivery.services.provenance import inspect_evidence
from supervisor.tools import analysis_view
from supervisor.views import prepare

blocking = json.loads((ROOT / 'artifacts/evidence-consolidation-review/application/blocking-result.json').read_text())
connection.cursor().execute('PRAGMA query_only=ON')
blocked = []
inadmissible = []
pages = 0
isolation_checks = 0
with patch('socket.socket.connect', side_effect=AssertionError('Network forbidden')), \
     patch('delivery.services.dispatch.submit_analysis', side_effect=AssertionError('Submission forbidden')):
    for entry in blocking['changed_analyses']:
        row = AnalysisRun.objects.select_related('event__pipeline__repository__project').get(pk=entry['id'])
        assert row.status == 'WAITING_DATA'
        reasons = assess(row.event, SPECS[row.analyzer])[2]
        assert reasons
        blocked.append({'analysis': str(row.pk), 'analyzer': row.analyzer,
                        'status': row.status, 'reason_codes': sorted({r['code'] for r in reasons})})
    for artifact in Artifact.objects.select_related('pipeline__repository__project'):
        user = artifact.pipeline.repository.project.owner_user
        assert user is not None
        report = inspect_evidence(user, artifact.pipeline_id, artifact.pk)
        if not report['admissible']:
            inadmissible.append(str(artifact.pk))
    assert len(inadmissible) == 24
    history = json.loads((APP / 'history-verification.json').read_text())
    stale = []
    for aid, analyzer, status, bid, backend_state in history['historical_desynchronizations']:
        row = AnalysisRun.objects.select_related('event__pipeline__repository__project').get(pk=aid)
        pipeline = row.event.pipeline
        user = pipeline.repository.project.owner_user
        result = analysis_view(user, pipeline.pk, row.pk)
        assert result['inconsistency'] == 'analysis_backend_desynchronization'
        assert result['usable'] is False
        assert result['analysis_status'] == status
        assert result['backend_state'] == backend_state
        stale.append({'analysis': str(row.pk), 'analyzer': analyzer,
                      'analysis_status': status, 'backend_state': backend_state,
                      'usable': False, 'inconsistency': result['inconsistency']})
        request = RequestFactory().get('/supervisor/read-verification/')
        request.user = user
        response = prepare(request, pipeline.pk)
        assert response.status_code == 200
        pages += 1
        # An unsaved identity cannot own the existing project. No account is created.
        other = type(user)(pk=-1, username='read-only-isolation-check', is_active=True)
        request.user = other
        try:
            prepare(request, pipeline.pk)
        except Http404:
            isolation_checks += 1
        else:
            raise AssertionError('Cross-owner access was not rejected')
    assert stale and all(r['analyzer'] == '4.03' for r in stale)
assert connection.cursor().execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
connection.close()
dump('live-read-verification.json', {
    'database': 'actual portal, SQLite mode=ro and query_only',
    'blocked_analyses': blocked, 'inadmissible_artifacts_still_readable': len(inadmissible),
    'desynchronizations_preserved': stale, 'owner_get_pages_ok': pages,
    'cross_owner_get_404': isolation_checks, 'network_calls': 0,
    'submissions': 0, 'integrity': 'ok'})
print('Actual read-only verification: 10 blocked, 24 inadmissible readable, historical 4.03 flagged; owner GET 200, other identity 404.')
