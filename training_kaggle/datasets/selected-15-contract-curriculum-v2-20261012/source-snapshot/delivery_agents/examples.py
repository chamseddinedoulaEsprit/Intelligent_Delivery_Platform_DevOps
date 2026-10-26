"""Explicitly fictional presentation fixtures, never production evidence."""
import copy
from datetime import datetime, timedelta, timezone
from .operations import FEATURES

NOW='2026-10-03T12:00:00Z'
PAST='2026-10-03T11:00:00Z'
ACTION={'id':'restart-worker','kind':'restart','environment':'lab','parameters':{'service':'worker'},'destructive':False,'reversible':True,'evidence_ids':['log-1']}
POLICY={'allowed_kinds':['restart'],'allowed_environments':['lab'],'allowed_parameters':{'restart':{'service':['worker']}},'approval_environments':[]}
GRAPH={'source':'build','nodes':{'build':{'duration_min':10,'state':'failed','owner':'build-team'},'test':{'duration_min':8,'state':'pending','owner':'qa'},'release':{'duration_min':3,'state':'pending','owner':'ops'}},'edges':[{'from':'build','to':'test','kind':'hard'},{'from':'test','to':'release','kind':'hard'}]}
LOGS=[{'id':'log-1','text':'Redis ResponseError: DB index is out of range; configuration mismatch redis db=99','available_at':PAST}]
DOCS=[{'id':'historical-fixture','text':'Redis DB index is out of range configuration mismatch','resolution':'Check the approved Redis database index, then verify an isolated vote.','available_at':'2026-09-01T12:00:00Z','resolution_available_at':'2026-09-02T12:00:00Z'}]


def example(aid):
    base={'decision_at':NOW,'_fixture':True,'provenance':'fictional_presentation_fixture'}
    if aid in FEATURES:
        names=FEATURES[aid];history=[]
        for i in range(64):
            at=datetime(2026,7,1,tzinfo=timezone.utc)+timedelta(days=i)
            history.append({'id':f'fictional-{i}','group_id':f'group-{i}','decision_at':at.isoformat(),
                'features_available_at':(at-timedelta(minutes=1)).isoformat(),
                'label_available_at':(at+timedelta(hours=2)).isoformat(),'available_at':(at+timedelta(hours=3)).isoformat(),
                'features':{k:float((i%2)*5+(i%7)/10+j) for j,k in enumerate(names)},'label':i%2})
        return {**base,'history':history,'features':{k:float(5+j) for j,k in enumerate(names)},'group_id':'current'}
    fixtures={
      '1.01':{'logs':LOGS,'phase':'application'},
      '1.03':{'incidents':[{'id':str(i),'started_at':'2026-10-03T10:00:00Z','restored_at':f'2026-10-03T10:{m:02}:00Z','available_at':PAST} for i,m in enumerate((10,20,30,40))]+[{'id':'open','started_at':'2026-10-03T11:30:00Z','available_at':NOW}],'incident_age_min':5},
      '1.04':{'test_attempts':[{'test_id':'test_vote','commit_id':'c1','environment_id':'lab','artifact_id':'digest1','seed':42,'order_id':'o1','outcome':s,'available_at':PAST} for s in ('pass','fail')]},
      '1.07':{'documents':DOCS,'query_text':'Redis DB index configuration'},
      '1.08':{'documents':DOCS,'query_text':'Redis DB index configuration'},
      '1.09':{'commits':[{'id':'c1','files':['vote/app.py'],'available_at':PAST},{'id':'c2','files':['README.md'],'available_at':PAST}],'symptom_files':['vote/app.py']},
      '2.01':{'action':ACTION,'checks':{'preconditions':True,'backup':True,'restoration_test':True,'scope_verified':True}},
      '2.02':{'observations':[{'id':'log-1','statement':'Redis rejected index 99','observed_at':PAST,'available_at':PAST}],'hypotheses':['Incorrect Redis database index']},
      '2.03':{'logs':LOGS,'components':[{'location':'/services/vote/redis/db','signatures':['DB index is out of range','redis db=99']},{'location':'worker','signatures':['worker stopped']}]},
      '2.04':{'action':{**ACTION,'destructive':True},'policy':POLICY},
      '2.09':{'action':{**ACTION,'environment':'production'},'policy':POLICY},
      '2.08':{'candidates':[ACTION,{**ACTION,'id':'unsafe','environment':'production'}],'policy':POLICY},
      '2.07':{'state':{'redis':{'db':99}},'changes':[{'path':'/redis/db','value':0}],'assertions':[{'path':'/redis/db','equals':0}]},
      '2.11':{'feedback':[{'context':'lab','action_kind':'restart','accepted':True,'restored':False,'outcome_available_at':PAST,'available_at':PAST}]},
      '2.14':{'event':{'id':'fixture-event','agent':'agent-2.14','decision':'review','token':'fictional-secret'}},
      '3.03':{'scan':{'complete':True,'scanner':'fictional-scanner','version':'fixture1','artifact':'fictional-artifact','available_at':PAST,'database_as_of':PAST,'findings':[{'id':'FIXTURE-001','severity':'HIGH','package':'fictional-package'}]},'policy':{'blocked_severities':['HIGH','CRITICAL'],'max_database_age_hours':24}},
      '3.04':{'expected_config':{'port':5432},'observed_config':{'port':5433},'reference_version':'fixture-ref'},
      '3.05':{'iac_resources':[{'id':'ssh','type':'security_group','properties':{'ingress':[{'cidr':'0.0.0.0/0','from_port':22,'to_port':22}]}}]},
      '3.12':{'target_context':{'environment':'lab','artifact':'fixture-image','procedure':'fixture-rollback'},'rollback_checks':{}},
      '3.06':{'commit_id':'c1','coverage_commit_id':'c1','changed_lines':{'app.py':[1,2,3]},'covered_lines':{'app.py':[1,3]}},
      '4.02':{'pipeline_graph':GRAPH},'4.09':{'pipeline_graph':GRAPH},'4.10':{'pipeline_graph':GRAPH},
      '4.03':{'context':'build-lab','history':[{'value':v,'context':'build-lab','available_at':PAST} for v in (9,10,11,9,10,11)],'observed_value':30,'minimum_delta':2},
      '4.04':{'period_start':'2026-10-01T00:00:00Z','period_end':NOW,'runs':[{'id':'r1','pipeline_type':'build','status':'success','duration_min':10,'finished_at':PAST,'available_at':PAST},{'id':'r2','pipeline_type':'build','status':'cancelled','duration_min':2,'finished_at':PAST,'available_at':PAST}]},
    }
    if aid in ('4.01','4.05'):
        g=copy.deepcopy(GRAPH)
        for n in g['nodes'].values():n['state']='pending'
        fixtures[aid]={'pipeline_graph':g,'context':'lab','duration_history':[{'node':n,'duration_min':v+j,'context':'lab','finished_at':PAST,'available_at':PAST} for j,n in enumerate(g['nodes']) for v in (5,10,15,20)],'deadline':'2026-10-03T12:35:00Z'}
    if aid not in fixtures:raise ValueError('Unknown idea')
    return copy.deepcopy({**base,**fixtures[aid]})
