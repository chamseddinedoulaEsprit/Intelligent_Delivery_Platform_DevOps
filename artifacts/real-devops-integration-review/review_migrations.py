"""Inspect proposal migration SQL using a strictly read-only real DB connection."""
import io, json, os, sys
from pathlib import Path
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path[:0]=[str(OUT/'proposed/devops_portal'),str(ROOT)]
os.environ['PORTAL_SECRET_KEY']='phase3-sql-review-only'
from django.conf import settings
import portal.settings as config
values={k:getattr(config,k) for k in dir(config) if k.isupper()}
values['DATABASES']={'default':{'ENGINE':'django.db.backends.sqlite3',
    'NAME':(ROOT/'devops_portal/runtime/portal.sqlite3').as_uri()+'?mode=ro','OPTIONS':{'uri':True}}}
settings.configure(**values)
import django;django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.core.management import call_command
connection.cursor().execute('PRAGMA query_only=ON')
targets=[('ci_integration','0001_initial'),('delivery','0002_alter_artifact_kind'),('workflow','0003_alter_jobrun_command_id')]
plan=MigrationExecutor(connection).migration_plan(targets)
assert {(m.app_label,m.name) for m,b in plan}==set(targets) and not any(b for m,b in plan)
report=[]
for app,name in targets:
    buffer=io.StringIO();call_command('sqlmigrate',app,name,stdout=buffer)
    sql=buffer.getvalue();(OUT/(app+'-migration.sql')).write_text(sql,encoding='utf-8')
    if app!='ci_integration':
        assert not any(x in sql.upper() for x in ('CREATE TABLE','ALTER TABLE','DROP TABLE','UPDATE ','DELETE '))
    report.append({'app':app,'name':name,'sql':app+'-migration.sql','applied_to_real_database':False})
assert connection.cursor().execute('PRAGMA integrity_check').fetchone()[0]=='ok'
connection.close()
(OUT/'migration-review.json').write_text(json.dumps({'plan':[[m.app_label,m.name,b] for m,b in plan],
    'migrations':report,'historical_field_changes':'Django state only, no SQLite DDL','live_writes':0},indent=2))
print('Three proposed migrations inspected; two are SQLite no-ops, CI creates only new tables. No live migration.')
