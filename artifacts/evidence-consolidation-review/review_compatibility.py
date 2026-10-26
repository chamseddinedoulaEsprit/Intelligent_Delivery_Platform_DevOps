"""Evaluate proposed read-only validators against live business rows; no saves.

SQLite is opened mode=ro AND query_only. No sessions/credentials are queried.
"""
import json
import os
from pathlib import Path
import sys
from collections import Counter
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path[:0]=[str(OUT/'proposed/devops_portal'),str(OUT),str(ROOT)]
os.environ['DJANGO_SETTINGS_MODULE']='review_settings'
os.environ['PORTAL_SECRET_KEY']='isolated-review-no-live-secrets'
import django
django.setup()
from django.conf import settings
from django.db import connections
db=ROOT/'devops_portal/runtime/portal.sqlite3'
connections.close_all()
settings.DATABASES['default']['NAME']=db.as_uri()+'?mode=ro'
settings.DATABASES['default']['OPTIONS']={'uri':True}
connection=connections['default']
connection.settings_dict=settings.DATABASES['default']
with connection.cursor() as cursor:
    cursor.execute('PRAGMA query_only=ON')
    cursor.execute('BEGIN')
from delivery.models import Artifact, AnalysisRun
from delivery.services.provenance import inspect_artifact
from delivery.services.dispatch import assess
from delivery.registry import SPECS, ARTIFACT_TYPES
details=[]
for a in Artifact.objects.select_related('pipeline__repository','pipeline__commit','job').order_by('kind','id'):
    details.append(inspect_artifact(a,a.pipeline))
impacts=[]
for row in AnalysisRun.objects.select_related('event__pipeline__repository','event__pipeline__commit','event__job').order_by('analyzer','id'):
    _,ids,reasons,reports=assess(row.event,SPECS[row.analyzer])
    impacts.append({'id':str(row.pk),'analyzer':row.analyzer,'stored_status':row.status,
        'proposed_admissible':not reasons,'reason_codes':sorted({r['code'] for r in reasons}),
        'submitted_or_terminal_preserved':bool(row.backend_run_id) or row.status not in ('READY','WAITING_DATA')})
connection.rollback();connections.close_all()
output={'read_only':True,'artifact_count':len(details),'admissible_count':sum(d['admissible'] for d in details),
    'reason_counts':dict(Counter(r['code'] for d in details for r in d['reasons'])),
    'missing_types':sorted(set(ARTIFACT_TYPES)-{d['artifact_type'] for d in details}),
    'artifacts':details,'analyses':impacts,
    'ready_would_block':sum(r['stored_status']=='READY' and not r['proposed_admissible'] for r in impacts)}
(OUT/'02-compatibility.json').write_text(json.dumps(output,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({k:output[k] for k in ('artifact_count','admissible_count','reason_counts','ready_would_block','missing_types')},ensure_ascii=False))
