"""Verify all historical rows and schemas; metadata additions are narrowly checked."""
import json
import sqlite3
from collections import Counter
from preflight import APP,ROOT,snapshot,dump,sha,protected

def main():
    before=json.loads((APP/'database-before.json').read_text())
    gate=json.loads((APP/'preflight.json').read_text())
    db=ROOT/'devops_portal/runtime/portal.sqlite3'
    con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True);con.execute('PRAGMA query_only=ON')
    con.execute('BEGIN')
    now=snapshot(con)
    added=set(now)-set(before)
    assert added=={'supervisor_investigation','supervisor_investigationstep'}
    assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert not con.execute('PRAGMA foreign_key_check').fetchall()
    metadata={'django_migrations','django_content_type','auth_permission'}
    for table,old in before.items():
        assert now[table]['schema']==old['schema'],'Historical schema changed: '+table
        if table not in metadata:assert now[table]==old,'Historical rows changed: '+table
        else:assert not (Counter(old['rows'])-Counter(now[table]['rows'])),'Existing metadata altered: '+table
    assert now['django_migrations']['count']==before['django_migrations']['count']+1
    assert con.execute("SELECT name FROM django_migrations WHERE app='supervisor'").fetchall()==[('0001_initial',)]
    assert now['django_content_type']['count']==before['django_content_type']['count']+2
    assert set(con.execute("SELECT model FROM django_content_type WHERE app_label='supervisor'").fetchall())=={('investigation',),('investigationstep',)}
    assert now['auth_permission']['count']==before['auth_permission']['count']+8
    assert con.execute("SELECT COUNT(*) FROM auth_permission p JOIN django_content_type c ON p.content_type_id=c.id WHERE c.app_label='supervisor'").fetchone()[0]==8
    # No grants to users/groups; their tables already compared above.
    for table in added:assert now[table]['count']==0,'Unexpected persisted investigation'
    stale=con.execute("SELECT a.id,a.analyzer,a.status,b.id,b.state FROM delivery_analysisrun a JOIN console_workflowrun b ON b.id=a.backend_run_id WHERE a.status IN ('QUEUED','RUNNING') AND b.state IN ('completed','completed_with_errors')").fetchall()
    con.rollback();con.close()
    expected=json.loads((APP/'before.json').read_text())
    for f in gate['changes']:expected[f['path']]=f['after']
    actual=protected()
    dbkey='devops_portal/runtime/portal.sqlite3'
    assert {k:v for k,v in expected.items() if k!=dbkey}=={k:v for k,v in actual.items() if k!=dbkey},'Source mutation outside approved diff'
    assert sha((APP/'portal-before-phase2.sqlite3').read_bytes())==gate['backup_sha256']
    report={'integrity':'ok','foreign_key_errors':0,'new_tables':sorted(added),
        'historical_schemas_unchanged':True,'historical_business_rows_unchanged':True,
        'artifacts_identical':now['delivery_artifact']['count'],'analyses_identical':now['delivery_analysisrun']['count'],
        'metadata_additions':{'migration':1,'content_types':2,'permissions':8,'user_or_group_grants':0},
        'historical_desynchronizations':stale,'approved_source_hashes_match':True,'unexpected_source_changes':[]}
    dump('history-verification.json',report);dump('after.json',actual)
    print(json.dumps(report))

if __name__=='__main__':main()
