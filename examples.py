FIX={'_fixture':True}
GRAPH={'source':'build','nodes':{'build':12,'test':9,'release':6,'monitor':4},'edges':[['build','test'],['test','release'],['release','monitor']]}
DOCS=[{'id':'old-1','text':'build failed package dependency version conflict','resolution_available_at':'2026-01-02T12:00:00Z','resolution':'Review lockfile and reproduce dependency resolution','available_at':'2026-01-01T12:00:00Z'},{'id':'old-2','text':'runner disk full no space left on device','resolution_available_at':'2026-02-02T12:00:00Z','resolution':'Review disk usage and cleanup policy','available_at':'2026-02-01T12:00:00Z'}]
EXAMPLES={
 '1.04':{'test_attempts':[{'test_id':'test_payment','commit_id':'c1','environment_id':'image1-runner1','outcome':'fail'},{'test_id':'test_payment','commit_id':'c1','environment_id':'image1-runner1','outcome':'pass'}]},
 '1.07':{'documents':DOCS,'query_text':'package dependency conflict','decision_at':'2026-03-01T12:00:00Z'},
 '1.08':{'documents':DOCS,'query_text':'package dependency conflict','decision_at':'2026-03-01T12:00:00Z'},
 '2.02':{'decision_at':'2026-03-01T12:00:00Z','observations':[{'id':'log-1','observed_at':'2026-03-01T11:50:00Z','available_at':'2026-03-01T11:51:00Z','statement':'Runner reports disk space exhausted'}]},
 '2.11':{'feedback':[{'recommendation_id':'r1','decision':'rejected','reason':'No authorization','outcome':'not_attempted','version':'v1'}]},
 '3.03':{'scan_complete':True,'database_as_of':'2026-02-01T00:00:00Z','dependencies':[{'ecosystem':'PyPI','name':'fixture-package','version':'1.0'}],'advisories':[{'id':'FIXTURE-001','ecosystem':'PyPI','name':'fixture-package','affected_versions':['1.0']}]},
 '3.04':{'reference_version':'fixture-ref1','expected_config':{'replicas':2,'service':{'port':8080}},'observed_config':{'replicas':3,'service':{'port':8080}},'approved_paths':[]},
 '3.05':{'scan_complete':True,'scanner_version':'fixture-scanner','iac_findings':[{'rule':'FIXTURE-PUBLIC-INGRESS','file':'main.tf','resource':'demo','evidence':'ingress 0.0.0.0/0'}]},
 '3.12':{'decision_at':'2026-03-01T00:00:00Z','target_context':{'environment':'fixture','artifact':'fixture-image','procedure':'fixture-procedure'},'rollback_checks':{}},
 '3.06':{'changed_lines':{'app.py':[4,5,6]},'covered_lines':{'app.py':[4,6]}},
 '4.02':{'pipeline_graph':GRAPH},'4.09':{'pipeline_graph':GRAPH},'4.10':{'pipeline_graph':GRAPH},
 '4.03':{'baseline_values':[9,10,11,9,10,11,10],'observed_value':22,'minimum_delta':2},
 '4.04':{'period_start':'2026-01-01T00:00:00Z','period_end':'2026-02-01T00:00:00Z','runs':[{'pipeline_type':'build','finished_at':'2026-01-10T12:00:00Z','status':'success','duration_min':12},{'pipeline_type':'build','finished_at':'2026-01-11T12:00:00Z','status':'failed','duration_min':9}]}}
def example(aid,mode='real'):
 if mode=='demo':return {**FIX,'severity':3,'duration_min':25,'retries':2,'changed_files':12,'coverage_pct':76}
 return {**FIX,**EXAMPLES.get(aid,{})}
