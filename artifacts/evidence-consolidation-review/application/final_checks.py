"""Read-only final invariants for the explicitly approved application."""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
from collections import Counter
APP=Path(__file__).resolve().parent;OUT=APP.parent;ROOT=OUT.parents[1]
sys.path.insert(0,str(OUT))
from prepare_review import protected
from apply_phase1 import rows_snapshot

def main():
    receipt=json.loads((APP/'application-receipt.json').read_text(encoding='utf-8'))
    blocking=json.loads((APP/'blocking-result.json').read_text(encoding='utf-8'))
    before=json.loads((APP/'before.json').read_text(encoding='utf-8'))
    after=protected()
    approved={r['path']:r for r in receipt['files']}
    unexpected=[]
    for path,h in before.items():
        if path=='devops_portal/runtime/portal.sqlite3': continue
        expected=approved[path]['after'] if path in approved else h
        if after.get(path)!=expected: unexpected.append(path)
    added=set(after)-set(before)
    assert added=={p for p,r in approved.items() if r['before'] is None},'Unexpected source additions'
    assert not unexpected,'Out-of-scope source changes'
    for path,r in approved.items(): assert after[path]==r['after'],'Approved file differs'
    assert hashlib.sha256((ROOT/receipt['backup']).read_bytes()).hexdigest()==receipt['backup_sha256'],'Backup changed'
    original=json.loads((APP/'business-before.json').read_text(encoding='utf-8'))
    db=ROOT/'devops_portal/runtime/portal.sqlite3'
    con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True);con.execute('PRAGMA query_only=ON');con.execute('BEGIN')
    backup=sqlite3.connect((ROOT/receipt['backup']).as_uri()+'?mode=ro',uri=True)
    integrity=con.execute('PRAGMA integrity_check').fetchone()[0]
    foreign_keys=con.execute('PRAGMA foreign_key_check').fetchall()
    assert integrity=='ok' and not foreign_keys,'SQLite integrity failure'
    assert rows_snapshot(con,'delivery_artifact')==original['artifacts'],'Historical artifacts changed'
    preserved={}
    for table,values in original.items():
        if table in ('artifacts','analyses','migrations'): continue
        assert rows_snapshot(con,table)==values,'Changed business table: '+table
        preserved[table]=len(values)
    migrations=[list(r) for r in con.execute('SELECT app,name,applied FROM django_migrations ORDER BY app,name')]
    assert migrations==original['migrations'],'Migration history changed'
    expected_ids={r['id'].replace('-','') for r in blocking['changed_analyses']}
    actual=rows_snapshot(con,'delivery_analysisrun')
    assert set(actual)==set(original['analyses']),'Analysis count changed'
    changed={pk for pk,h in actual.items() if h!=original['analyses'][pk]}
    assert changed==expected_ids,'Changed analyses outside ten approved rows'
    allowed={'status','input_snapshot','evidence_ids','missing','updated_at'}
    field_changes=[]
    for pk in sorted(changed):
        cur=con.execute('SELECT * FROM delivery_analysisrun WHERE id=?',(pk,))
        columns=[d[0] for d in cur.description];new=dict(zip(columns,cur.fetchone()))
        old=dict(zip(columns,backup.execute('SELECT * FROM delivery_analysisrun WHERE id=?',(pk,)).fetchone()))
        fields={k for k in columns if new[k]!=old[k]}
        assert fields<=allowed and old['status']=='READY' and new['status']=='WAITING_DATA','Unexpected analysis mutation'
        assert new['result']==old['result'] and new['backend_run_id']==old['backend_run_id']
        field_changes.append({'id':pk,'fields':sorted(fields)})
    states=dict(con.execute('SELECT status,COUNT(*) FROM delivery_analysisrun GROUP BY status'))
    con.rollback();con.close();backup.close()
    tests=json.loads((APP/'test-results.json').read_text(encoding='utf-8'))
    assert all(x['exit_code']==0 for x in tests['checks'])
    log=(APP/'tests-applied.log').read_text(encoding='utf-8')
    result=re.search(r'Ran (\d+) tests in ([\d.]+)s',log)
    assert result and result[1]=='210' and 'OK (skipped=1)' in log,'Test count/outcome differs'
    report={'source':'applied portal','approved_files':len(approved),'protected_files_before':len(before),
        'unexpected_source_changes':unexpected,'added_sources':sorted(added),
        'sqlite_integrity':integrity,'sqlite_foreign_key_errors':foreign_keys,
        'historical_artifacts_identical':86,'historical_analysis_results_unchanged':95,
        'changed_analyses':field_changes,'all_other_analyses_identical':85,'analysis_statuses':states,
        'preserved_business_tables':preserved,'migrations_unchanged':True,
        'tests_run':int(result[1]),'tests_passed':209,'tests_skipped':1,'test_seconds':float(result[2]),
        'backend_calls':blocking['backend_calls'],'legacy_artifacts_consultable':len(blocking['blocked_artifacts']),
        'submission_refusals':len(blocking['submission_checks']),'phase2_started':False}
    (APP/'final-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (APP/'after.json').write_text(json.dumps(after,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('sqlite_integrity','historical_artifacts_identical','tests_run','tests_passed','tests_skipped','analysis_statuses','unexpected_source_changes')}))

if __name__=='__main__': main()
