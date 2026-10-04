"""Explicit offline training and hashed local registry, never fit during inference."""
import json
import re
import uuid
from pathlib import Path
import joblib
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score,brier_score_loss
from delivery_agents.operations import FEATURES
from delivery_agents.validation import instant,eligible,number,digest,missing,outcome
from .contracts import validate_input
from .store import utc

class Registry:
    def __init__(self,root,store):self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True);self.store=store
    def train(self,aid,p,*,allow_fixture=False):
        if aid not in FEATURES:raise ValueError('No supervised target for this idea')
        p,_=validate_input(aid,p)
        if p.get('_fixture') and not allow_fixture:raise ValueError('Fixture training requires an explicit lab flag')
        rows,_=eligible(p['history'],p['decision_at']);rows=sorted(rows,key=lambda r:instant(r['decision_at']))
        if len({r['id'] for r in rows})!=len(rows):raise ValueError('Duplicate training IDs')
        for row in rows:
            if not instant(row['features_available_at'])<=instant(row['decision_at'])<instant(row['label_available_at'])<=instant(row['available_at']):raise ValueError('Feature/label chronology invalid')
        a,b=int(len(rows)*.6),int(len(rows)*.8);train,val,test=rows[:a],rows[a:b],rows[b:]
        testgroups={r['group_id'] for r in test};val=[r for r in val if r['group_id'] not in testgroups]
        groups=testgroups|{r['group_id'] for r in val};train=[r for r in train if r['group_id'] not in groups]
        if not val or not test:raise ValueError('Three chronological partitions required')
        train=[r for r in train if instant(r['label_available_at'])<min(instant(x['decision_at']) for x in val)]
        val=[r for r in val if instant(r['label_available_at'])<min(instant(x['decision_at']) for x in test)]
        for name,part in [('train',train),('validation',val),('test',test)]:
            if len(part)<4 or len({r['label'] for r in part})<2:raise ValueError(f'Insufficient independent classes/rows in {name}')
        names=FEATURES[aid]
        def X(rs):return [[number(r['features'][k]) for k in names] for r in rs]
        model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=300,random_state=42))
        model.fit(X(train),[r['label'] for r in train])
        metrics={}
        prior=sum(r['label'] for r in train)/len(train)
        for name,part in [('validation',val),('test',test)]:
            scores=model.predict_proba(X(part))[:,1];labels=[r['label'] for r in part]
            metrics[name]={'rows':len(part),'balanced_accuracy':float(balanced_accuracy_score(labels,scores>=.5)),
                           'brier':float(brier_score_loss(labels,scores)),
                           'constant_training_prior':prior,
                           'constant_baseline_brier':float(brier_score_loss(labels,[prior]*len(labels))),
                           'constant_baseline_balanced_accuracy':float(balanced_accuracy_score(labels,[int(prior>=.5)]*len(labels)))}
        version=aid+'-'+uuid.uuid4().hex
        directory=self.root/version;directory.mkdir();path=directory/'model.joblib';joblib.dump(model,path)
        import hashlib
        manifest={'version':version,'idea':aid,'features':list(names),'trained_at':utc(),'training_as_of':p['decision_at'],
          'scope':'fictional_lab_only' if p.get('_fixture') else 'unverified_offline_training',
          'source_provenance':p.get('provenance','unverified'),'dataset_digest':digest(rows),
          'model_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'algorithm':'StandardScaler+LogisticRegression(C=1)',
          'score_type':'uncalibrated_logistic_output','metrics':metrics,'partition_groups':{
          name:sorted({r['group_id'] for r in part}) for name,part in [('train',train),('validation',val),('test',test)]},
          'production_approved':False,'threshold':.5,'threshold_selected_on_test':False}
        (directory/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        with self.store.connect() as db:db.execute('INSERT INTO models VALUES(?,?,?,?,0)',(version,aid,json.dumps(manifest),utc()))
        return manifest
    def predict(self,aid,p):
        version=p.get('model_version')
        if not version:return missing('Explicit separately trained model_version; no training during inference')
        if not re.fullmatch(r'[0-9]\.[0-9]{2}-[a-f0-9]{32}',version):raise ValueError('Invalid model version')
        with self.store.connect() as db:row=db.execute('SELECT manifest_json FROM models WHERE version=? AND idea=?',(version,aid)).fetchone()
        if not row:return missing('Registered version for this target')
        manifest=json.loads(row['manifest_json'])
        if manifest['scope']=='fictional_lab_only' and not p.get('_fixture'):return missing('Model validated for non-fixture inputs')
        if instant(manifest['trained_at'])>instant(p['decision_at']):return missing('Model existing before the decision')
        import hashlib
        path=self.root/version/'model.joblib'
        if hashlib.sha256(path.read_bytes()).hexdigest()!=manifest['model_sha256']:raise ValueError('Model integrity failure')
        model=joblib.load(path) # Only our owned, hash-checked registry; never an uploaded pickle.
        score=float(model.predict_proba([[number(p['features'][n]) for n in manifest['features']]])[0,1])
        return outcome('scored',{'class_score':score,'score_type':manifest['score_type'],'model_version':version,
          'model_scope':manifest['scope'],'training_as_of':manifest['training_as_of'],'production_approved':False},
          limitations=['Offline versioned baseline; no per-request fitting, calibration or production approval.'])
