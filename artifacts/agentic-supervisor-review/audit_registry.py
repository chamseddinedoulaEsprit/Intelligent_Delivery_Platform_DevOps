"""Read-only business capabilities; no session access, sync or backend call."""
from collections import Counter
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path[:0]=[str(ROOT/'devops_portal'),str(ROOT)]
os.environ['DJANGO_SETTINGS_MODULE']='portal.settings'
os.environ['PORTAL_SECRET_KEY']='read-only-audit-not-the-live-secret'
import django
django.setup()
from django.db import connection
from workflow.models import PipelineRun
from delivery.registry import SPECS
from delivery.services.dispatch import capabilities

with connection.cursor() as cur:cur.execute('PRAGMA query_only=ON')
rows=[]
with patch('requests.sessions.Session.request',side_effect=AssertionError('No network in registry audit')):
    for run in PipelineRun.objects.select_related('repository__project__owner_user'):
        user=run.repository.project.owner_user
        if user is None:continue
        for item in capabilities(user,run.pk):
            rows.append({'pipeline':str(run.pk),'analyzer':item['analyzer'],
                'admissible':item['admissible'],'analysis_status':item['analysis_status'],
                'engine_observed':item['engine_observed'],'reason_codes':sorted({x['code'] for x in item['reasons']})})
summary=[]
for key,spec in SPECS.items():
    selected=[r for r in rows if r['analyzer']==key]
    summary.append({'analyzer':key,'role':spec.objective,'event':spec.event,'artifacts':spec.artifacts,
        'configured_engine':spec.engine,'event_candidates':len(selected),
        'evidence_admissible':sum(r['admissible'] for r in selected),
        'historical_states':dict(Counter(r['analysis_status'] for r in selected)),
        'availability':'connector_unavailable' if key=='3.06' else 'runtime_not_verified',
        'reason_codes':sorted({c for r in selected for c in r['reason_codes']}),'limitation':spec.limit})
(OUT/'capability-audit.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({'registered':len(summary),'candidate_events':len(rows),
                  'admissible':sum(x['evidence_admissible'] for x in summary),'writes':0}))
