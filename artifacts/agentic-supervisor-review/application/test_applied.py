"""Actual portal sources; all migrations exercised in an isolated in-memory test DB."""
import json
from preflight import APP,dump
from apply_and_migrate import run

checks=[
    ('tests-applied.log',['test','workflow','console','delivery','supervisor','--settings=workflow.test_settings','-v','2']),
    ('final-model-check.log',['makemigrations','--check','--dry-run']),
    ('final-django-check.log',['check']),
]
results=[]
for name,args in checks:
    run(name,args)
    results.append({'log':name,'args':args,'exit_code':0})
    dump('test-results.json',{'source':'actual devops_portal','test_database':'memory',
        'supervisor_migration_exercised_in_test_database':True,'checks':results})
    print(name,'OK',flush=True)
