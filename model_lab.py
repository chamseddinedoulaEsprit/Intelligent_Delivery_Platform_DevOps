from pathlib import Path
from datetime import datetime, timezone
import json,uuid,re,threading,hashlib,importlib.metadata
import pandas as pd
import numpy as np
import joblib
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score, average_precision_score, log_loss
import demo_models
import capabilities

ROOT=Path(__file__).resolve().parent; REGISTRY=ROOT/'models'
DEMO_LOCK=threading.RLock()
SPECS={
 '1.01':{'unit':'failed_job','features':['log_text'],'target':'failure_category','text':True},
 '1.02':{'unit':'pipeline_run_before_start','features':['changed_files','prior_module_failure_rate','runner_load','workflow_changed','dependency_changes'],'target':'run_failed'},
 '3.01':{'unit':'deployment_after_tests','features':['changed_files','test_failure_count','changed_line_coverage_pct','prior_deployment_failure_rate','config_diff_count'],'target':'post_deploy_incident'},
 '3.02':{'unit':'module_change','features':['module_churn','prior_confirmed_defect_rate','complexity_delta','changed_line_coverage_pct'],'target':'confirmed_module_defect'},
 '2.06':{'unit':'specific_rollback_action','features':['rollback_test_age_hours','schema_change_count','prior_rollback_restoration_rate','incident_age_min'],'target':'service_restored'},
}
SOURCE_IDS={'1.04','1.07','1.08','2.02','2.11','3.03','3.04','3.05','3.12','3.06','4.02','4.03','4.04','4.09','4.10'}

def catalog():
    rows=demo_models.catalog()
    for row in rows:
        aid=row['id'];row['real_support']='trainable_with_verified_labels' if aid in SPECS else 'local_source_based_prototype' if aid in SOURCE_IDS else 'requires_specialized_implementation'
        row['training_contract']=SPECS.get(aid);row['demo_only_estimator']=aid not in demo_models.RULES
    return rows

def create_version(mode):
    version=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]
    folder=REGISTRY/mode/version;folder.mkdir(parents=True,exist_ok=False);return version,folder

def pointer(mode,aid,version):
    p=REGISTRY/mode/'latest.json';data=json.loads(p.read_text()) if p.exists() else {};data[aid]=version
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(data,indent=2));tmp.replace(p)

def train_demo():
    version,folder=create_version('demo');demo_models.MODEL_DIR=folder
    report=demo_models.train_all()
    (folder/'manifest.json').write_text(json.dumps({'version':version,'mode':'demo','source':'synthetic_generator','report':report},indent=2,ensure_ascii=False))
    for aid in demo_models.NAMES:pointer('demo',aid,version)
    return {'version':version,'report':report,'warning':'Synthetic generator evaluation only; no business validation'}

def _date(series):return series.map(lambda value:pd.Timestamp(capabilities.timestamp(value)))

def train_real(aid,csv,dataset_as_of=None):
    if aid not in SPECS:raise ValueError('No justified real-data trainer for this idea. See CONTRACTS.md')
    if not dataset_as_of:raise ValueError('dataset_as_of with explicit timezone is required')
    cutoff=pd.Timestamp(capabilities.timestamp(dataset_as_of));fit_at=datetime.now(timezone.utc)
    if cutoff>pd.Timestamp(fit_at):raise ValueError('dataset_as_of cannot be in the future')
    spec=SPECS[aid];df=pd.read_csv(csv)
    required=['entity_id','group_id','decision_at','features_available_at','label_available_at',spec['target']]+spec['features']
    missing=[k for k in required if k not in df]
    if missing:raise ValueError('Missing columns: '+', '.join(missing))
    if df[required].isna().any().any():raise ValueError('Required data are incomplete. Resolve or explicitly exclude cases with an audited policy; no automatic row deletion')
    if aid != '1.01':
        labels=pd.to_numeric(df[spec['target']],errors='coerce')
        if labels.isna().any() or not labels.isin([0,1]).all():raise ValueError('Invalid binary target: only 0/1 are allowed')
        df[spec['target']]=labels.astype(int)
    for col in ('decision_at','features_available_at','label_available_at'):df[col]=_date(df[col])
    if (df.features_available_at>df.decision_at).any():raise ValueError('Future features detected: features_available_at is after decision_at')
    if (df.label_available_at<df.decision_at).any():raise ValueError('Outcome label must not precede the decision for these contracts')
    if df.entity_id.duplicated().any():raise ValueError('Duplicate entity_id; use separate IDs and shared group_id for checkpoints/retries')
    input_rows=len(df);eligible=(df.decision_at<=cutoff)&(df.label_available_at<=cutoff)
    excluded_cutoff=int((~eligible).sum());df=df[eligible].sort_values('decision_at');dates=df.decision_at.drop_duplicates().tolist()
    if len(dates)<3:raise ValueError('At least three distinct time boundaries required; this is a software condition, not statistical sufficiency')
    val_start=dates[min(len(dates)-2,max(1,int(.7*len(dates))))];test_start=dates[min(len(dates)-1,max(2,int(.85*len(dates))))]
    train=df[(df.decision_at<val_start)&(df.label_available_at<val_start)].copy()
    val=df[(df.decision_at>=val_start)&(df.decision_at<test_start)&(df.label_available_at<test_start)].copy()
    test=df[df.decision_at>=test_start].copy()
    # Exclude earlier occurrences of groups appearing in later blocks, never move future records into training.
    train=train[~train.group_id.isin(set(val.group_id)|set(test.group_id))];val=val[~val.group_id.isin(set(test.group_id))]
    if any(block.empty for block in (train,val,test)):raise ValueError('Temporal maturity/group purge leaves an empty block. Revisit observation periods and data volume')
    if train[spec['target']].nunique()<2:raise ValueError('Training needs at least two classes; labels and volume must be reviewed')
    if spec.get('text'):
        X=lambda block:block.log_text.astype(str);est=Pipeline([('text',TfidfVectorizer(ngram_range=(1,2),min_df=1)),('model',LogisticRegression(max_iter=1000,class_weight='balanced'))])
    else:
        X=lambda block:block[spec['features']].apply(pd.to_numeric,errors='raise');est=Pipeline([('scale',StandardScaler()),('model',LogisticRegression(max_iter=1000,class_weight='balanced'))])
    est.fit(X(train),train[spec['target']].astype(str))
    report={}
    for name,block in [('validation',val),('test',test)]:
        y=block[spec['target']].astype(str);pred=est.predict(X(block));scores=est.predict_proba(X(block));classes=est.classes_
        metrics={'rows':len(block),'macro_f1':float(f1_score(y,pred,average='macro'))}
        if all(label in classes for label in y):metrics['log_loss']=float(log_loss(y,scores,labels=classes))
        if len(classes)==2 and '1' in classes and y.nunique()==2:metrics['average_precision']=float(average_precision_score((y=='1').astype(int),scores[:,list(classes).index('1')]))
        report[name]=metrics
    version,folder=create_version('real')
    manifest={'id':aid,'version':version,'mode':'real','source_name':Path(csv).name,'dataset_as_of':cutoff.isoformat(),'fit_started_at':fit_at.isoformat(),'eligible_from':datetime.now(timezone.utc).isoformat(),'data_sha256':hashlib.sha256(Path(csv).read_bytes()).hexdigest(),'trainer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'dependencies':{k:importlib.metadata.version(k) for k in ('pandas','numpy','scikit-learn','joblib')},'unit':spec['unit'],'features':spec['features'],'target':spec['target'],'split':{'validation_start':str(val_start),'test_start':str(test_start),'train_rows':len(train),'validation_rows':len(val),'test_rows':len(test),'input_rows':input_rows,'excluded_after_dataset_as_of':excluded_cutoff,'purged_or_unmatured_rows':len(df)-len(train)-len(val)-len(test)},'report':report,'calibrated':False,'limitations':['One chronological split only; requires rolling evaluation and user-defined success criteria','Raw classifier scores are not calibrated probabilities','Sample size sufficiency is not established by this trainer']}
    joblib.dump({'model':est,'manifest':manifest},folder/(aid.replace('.','_')+'.joblib'));(folder/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False));pointer('real',aid,version);return manifest

def version_path(mode,aid,version=None):
    if mode not in ('real','demo'):raise ValueError('mode must be real or demo')
    if version is None:
        p=REGISTRY/mode/'latest.json'
        if not p.exists():return None,None
        version=json.loads(p.read_text()).get(aid)
    if not version:return None,None
    if not re.fullmatch(r'[A-Za-z0-9_-]+',version):raise ValueError('Invalid version')
    folder=REGISTRY/mode/version
    return folder/(aid.replace('.','_')+'.joblib'),version

def predict(aid,p,mode='real',version=None):
    row=next((x for x in catalog() if x['id']==aid),None)
    if not row:raise ValueError('Unknown idea')
    if mode=='demo':
        if aid in demo_models.RULES:
            return {'id':aid,'mode':'demo',**capabilities.need('Use source mode with explicit evidence; no numerical boolean proxy for this control')}
        path,version=version_path('demo',aid,version)
        if not path:return {'id':aid,**capabilities.need('Run python train.py --demo explicitly')}
        with DEMO_LOCK:
            demo_models.MODEL_DIR=path.parent;out=demo_models.predict(aid,p)
        score=out.pop('confidence',None);out['score']=score;out['score_type']='uncalibrated_class_score' if aid not in demo_models.UNSUPERVISED else 'anomaly_score' if aid=='4.03' else 'retrieval_similarity' if aid=='1.07' else None
        out.update(mode='demo',version=version,status='synthetic_demo',warning='Synthetic numerical demonstration only; does not implement this idea with its actual data contract. No real-project performance claimed.')
        return out
    if mode!='real':raise ValueError('mode must be real or demo')
    path,version=version_path('real',aid,version)
    if aid in SPECS and path and path.exists():
        spec=SPECS[aid];missing=[f for f in spec['features'] if f not in p or p[f] is None]
        if missing:return {'id':aid,**capabilities.need(*missing)}
        if not p.get('decision_at') or not p.get('features_available_at'):return {'id':aid,**capabilities.need('decision_at','features_available_at')}
        decision=capabilities.timestamp(p['decision_at'])
        if capabilities.timestamp(p['features_available_at'])>decision:raise ValueError('Future features at prediction time')
        b=joblib.load(path)
        if not b['manifest'].get('eligible_from') or decision<capabilities.timestamp(b['manifest']['eligible_from']):raise ValueError('Model was not available at decision_at; select an eligible historical version or train a replay model at that origin')
        X=[str(p['log_text'])] if spec.get('text') else pd.DataFrame([{f:float(p[f]) for f in spec['features']}]);est=b['model'];scores=est.predict_proba(X)[0]
        out=capabilities.result('predicted',{'label':str(est.predict(X)[0]),'class_scores':{str(k):float(v) for k,v in zip(est.classes_,scores)}},limitations=b['manifest']['limitations'])
        out.update(score_type='uncalibrated_classifier_score',score=float(max(scores)),version=version,provenance=b['manifest'])
    elif aid in SPECS:
        spec=SPECS[aid]
        out=capabilities.result('needs_training_data',{'unit':spec['unit'],'required_columns':['entity_id','group_id','decision_at','features_available_at','label_available_at',spec['target']]+spec['features'],'command':f'python train.py --idea {aid} --csv YOUR_LABELLED_DATA.csv --dataset-as-of ISO_TIMESTAMP'})
    elif aid not in SOURCE_IDS:
        out=capabilities.result('not_implemented',{'reason':'This objective needs a specialized implementation; a synthetic classifier does not implement it','contract':'See CONTRACTS.md'})
    else:out=capabilities.run(aid,p)
    out.update(id=aid,name=row['name'],bo=row['bo'],selection=row['status'],mode='real',input_provenance='fixture' if p.get('_fixture') else 'user_supplied_unverified')
    return out
