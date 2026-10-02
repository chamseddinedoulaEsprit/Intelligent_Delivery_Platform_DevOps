"""Local baseline models and specialist decision engines for all 27 project ideas."""
from pathlib import Path
import joblib
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier, RandomForestRegressor, IsolationForest
from sklearn.cluster import KMeans
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import NearestNeighbors
import pandas as pd

ROOT=Path(__file__).resolve().parent
MODEL_DIR=ROOT/'models'
FEATURES=['severity','duration_min','retries','changed_files','module_failure_rate','dependency_alert','config_drift','coverage_pct','rollback_available','rollback_tested','schema_compatible','queue_growth','downstream_count','deploy_failures','open_incidents','error_rate','iac_risk','sla_minutes','env_delta','sensitive_files','test_fail_rate','security_criticality','workers_busy']
NAMES={
'1.01':'Classification automatique des défaillances','1.02':'Prédiction des échecs avant exécution','1.03':'Estimation du MTTR','1.04':'Détection des tests instables','1.07':'Recherche d’incidents similaires','1.09':'Détection du commit fautif','1.08':'Recommandation de correctif',
'2.01':'Risque et confiance de l’action','2.02':'Explication de cause racine','2.03':'Localisation de panne','2.07':'Simulation à blanc d’action','2.06':'Prédiction de succès du rollback','2.11':'Apprentissage des décisions humaines',
'3.01':'Risque pré-déploiement','3.02':'Prédiction de défaut par module','3.03':'Blocage de dépendance vulnérable','3.04':'Détection de dérive de configuration','3.05':'Détection de risque IaC','3.12':'Préparation au rollback','3.06':'Détection de lacune de couverture',
'4.01':'Prévision des délais de livraison','4.02':'Propagation du risque inter-pipelines','4.03':'Détection précoce d’anomalies','4.04':'Clustering des comportements CI/CD','4.05':'Prédiction de dépassement SLA','4.09':'Analyse du chemin critique','4.10':'Cartographie de l’impact incident'}
BO={**{k:'BO1' for k in ('1.01','1.02','1.03','1.04','1.07','1.09','1.08')},**{k:'BO2' for k in ('2.01','2.02','2.03','2.07','2.06','2.11')},**{k:'BO3' for k in ('3.01','3.02','3.03','3.04','3.05','3.12','3.06')},**{k:'BO4' for k in ('4.01','4.02','4.03','4.04','4.05','4.09','4.10')}}
BACKUPS={'1.07','1.09','1.08','2.07','2.06','2.11','3.05','3.12','3.06','4.05','4.09','4.10'}
RULES={'3.03','3.04','3.05','3.12','4.09','4.10'}
UNSUPERVISED={'1.07','4.03','4.04'}
REGRESSION={'1.03','4.01','4.02'}

def catalog():
    rows=[]
    for key,name in NAMES.items():
        kind='rules/graph' if key in RULES else 'unsupervised' if key in UNSUPERVISED else 'regression' if key in REGRESSION else 'classification'
        rows.append({'id':key,'bo':BO[key],'status':'backup' if key in BACKUPS else 'selected','name':name,'mode':kind,'local':True})
    return rows

def normalize(payload):
    x={k:float(payload.get(k,0) or 0) for k in FEATURES}
    defaults={'severity':3,'duration_min':20,'retries':1,'changed_files':8,'module_failure_rate':.1,'coverage_pct':75,'rollback_available':1,'rollback_tested':0,'schema_compatible':1,'sla_minutes':60,'workers_busy':.5}
    for k,v in defaults.items():
        if k not in payload: x[k]=v
    x['severity']=min(5,max(1,x['severity'])); x['coverage_pct']=min(100,max(0,x['coverage_pct']))
    return x

def matrix(x): return np.array([[x[k] for k in FEATURES]],dtype=float)

def synthetic_data(n=1600,seed=34):
    rng=np.random.default_rng(seed)
    X=np.column_stack([
      rng.integers(1,6,n),rng.gamma(3,12,n),rng.poisson(1.5,n),rng.integers(1,50,n),rng.beta(2,10,n),rng.binomial(1,.12,n),rng.binomial(1,.16,n),rng.uniform(25,100,n),rng.binomial(1,.8,n),rng.binomial(1,.45,n),rng.binomial(1,.87,n),rng.binomial(1,.2,n),rng.integers(0,12,n),rng.poisson(1,n),rng.poisson(2,n),rng.gamma(1.5,2,n),rng.binomial(1,.12,n),rng.uniform(30,120,n),rng.uniform(0,1,n),rng.binomial(1,.08,n),rng.beta(1.5,8,n),rng.integers(1,6,n),rng.uniform(0,1,n)])
    d={k:X[:,i] for i,k in enumerate(FEATURES)}
    risk=.10*d['severity']+.025*d['retries']+.012*d['changed_files']+1.1*d['dependency_alert']+.65*d['config_drift']+.5*d['module_failure_rate']+.35*d['iac_risk']
    return X,d,risk,rng

def targets(d,risk,rng):
    n=len(risk); noisy=lambda y,p=.08: np.where(rng.random(n)<p,rng.permutation(y),y)
    failure=np.where(d['dependency_alert']>.5,'dependency',np.where(d['config_drift']>.5,'configuration',np.where(d['iac_risk']>.5,'infrastructure',np.where(d['test_fail_rate']>.25,'test','code'))))
    fix=np.where(d['dependency_alert']>.5,'pin_dependency',np.where(d['config_drift']>.5,'restore_config',np.where(d['test_fail_rate']>.25,'stabilize_test','inspect_commit')))
    root=np.where(d['dependency_alert']>.5,'dependency',np.where(d['config_drift']>.5,'configuration',np.where(d['error_rate']>4,'infrastructure','code_or_test')))
    service=np.where(d['error_rate']>6,'api',np.where(d['queue_growth']>.5,'runner_queue',np.where(d['dependency_alert']>.5,'package_service',np.where(d['config_drift']>.5,'config_service','test_worker'))))
    return {
      '1.01':noisy(failure),'1.02':noisy((risk>.95).astype(int)), '1.03':np.maximum(3,8+d['severity']*13+d['retries']*7+d['open_incidents']*3+rng.normal(0,12,n)),
      '1.04':noisy((d['retries']>=2).astype(int)), '1.09':noisy((risk>.9).astype(int)), '1.08':noisy(fix),
      '2.01':noisy(np.where(risk>1.6,'low',np.where(risk>.9,'medium','high'))), '2.02':noisy(root), '2.03':noisy(service),
      '2.07':noisy(((d['rollback_available']>.5)&(d['schema_compatible']>.5)&(risk<1.2)).astype(int)),
      '2.06':noisy(((d['rollback_available']>.5)&(d['rollback_tested']>.5)&(d['schema_compatible']>.5)).astype(int)),
      '2.11':noisy((risk<1.1).astype(int)), '3.01':noisy(np.where(risk>1.7,'high',np.where(risk>.95,'medium','low'))),
      '3.02':noisy((d['module_failure_rate']*2+d['changed_files']*.018+d['test_fail_rate']>.65).astype(int)),
      '3.06':noisy(((d['coverage_pct']<70)|(d['test_fail_rate']>.35)).astype(int)),
      '4.01':np.maximum(1,d['duration_min']*(1+d['retries']*.06+d['workers_busy']*.25)+rng.normal(0,5,n)),
      '4.02':d['downstream_count']*(risk.clip(0,3)) + rng.normal(0,1,n),
      '4.05':noisy((d['duration_min']+d['retries']*5+d['open_incidents']*3>d['sla_minutes']).astype(int)),
    }

def make_estimator(agent_id):
    if agent_id in REGRESSION: core=RandomForestRegressor(n_estimators=100,min_samples_leaf=2,random_state=42,n_jobs=-1)
    elif agent_id=='1.07': core=NearestNeighbors(n_neighbors=5)
    elif agent_id=='4.03': core=IsolationForest(n_estimators=150,contamination=.12,random_state=42)
    elif agent_id=='4.04': core=KMeans(n_clusters=4,n_init=10,random_state=42)
    elif agent_id in ('1.01','1.08','2.02','2.03','2.01','3.01'): core=ExtraTreesClassifier(n_estimators=120,min_samples_leaf=2,random_state=42,n_jobs=-1,class_weight='balanced')
    else: core=RandomForestClassifier(n_estimators=120,min_samples_leaf=2,random_state=42,n_jobs=-1,class_weight='balanced')
    return Pipeline([('scale',StandardScaler()),('model',core)])

def train_all(seed=34):
    MODEL_DIR.mkdir(exist_ok=True)
    for old in MODEL_DIR.glob('*.joblib'): old.unlink()
    X,d,risk,rng=synthetic_data(seed=seed); ys=targets(d,risk,rng); report=[]
    for row in catalog():
        aid=row['id']
        if aid in RULES: continue
        est=make_estimator(aid); bundle={'id':aid,'name':row['name'],'model':est,'features':FEATURES,'training_source':'synthetic_demo','seed':seed}
        if aid in UNSUPERVISED:
            est.fit(X); bundle['model']=est; metric={'metric':'fit_rows','value':len(X)}
        else:
            y=ys[aid]; strat=y if len(set(y))<20 else None
            Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.22,random_state=42,stratify=strat)
            est.fit(Xtr,ytr); pred=est.predict(Xte)
            if aid in REGRESSION: metric={'metric':'MAE_demo','value':round(float(mean_absolute_error(yte,pred)),3)}
            else: metric={'metric':'F1_macro_demo','value':round(float(f1_score(yte,pred,average='macro')),3)}
        joblib.dump(bundle,MODEL_DIR/f'{aid.replace(".","_")}.joblib'); report.append({'id':aid,'name':row['name'],'mode':row['mode'],**metric})
    return report

TARGET_COLUMNS={
 '1.01':'target_1_01','1.02':'target_1_02','1.03':'target_1_03','1.04':'target_1_04','1.09':'target_1_09','1.08':'target_1_08',
 '2.01':'target_2_01','2.02':'target_2_02','2.03':'target_2_03','2.07':'target_2_07','2.06':'target_2_06','2.11':'target_2_11',
 '3.01':'target_3_01','3.02':'target_3_02','3.06':'target_3_06','4.01':'target_4_01','4.02':'target_4_02','4.05':'target_4_05'}

def train_from_csv(csv_path):
    """Train supervised models from labelled pipeline rows; fit unsupervised models from features."""
    df=pd.read_csv(csv_path); missing=[f for f in FEATURES if f not in df.columns]
    if missing: raise ValueError('CSV missing required feature columns: '+', '.join(missing))
    MODEL_DIR.mkdir(exist_ok=True)
    for old in MODEL_DIR.glob('*.joblib'): old.unlink()
    report=[]; X=df[FEATURES].apply(pd.to_numeric,errors='coerce')
    for row in catalog():
        aid=row['id']
        if aid in RULES: continue
        if aid in UNSUPERVISED:
            xx=X.dropna()
            if len(xx)<30: raise ValueError(f'{aid}: at least 30 complete rows are needed')
            est=make_estimator(aid); est.fit(xx); bundle={'id':aid,'name':row['name'],'model':est,'features':FEATURES,'training_source':Path(csv_path).name}
            metric={'metric':'fit_rows','value':int(len(xx))}
        else:
            col=TARGET_COLUMNS[aid]
            if col not in df.columns:
                report.append({'id':aid,'name':row['name'],'status':'needs_labels','required_target':col}); continue
            xy=pd.concat([X,df[col].rename('__target')],axis=1).dropna(); y=xy.pop('__target')
            if len(xy)<40:
                report.append({'id':aid,'name':row['name'],'status':'needs_more_labels','required_target':col,'labelled_rows':int(len(xy))}); continue
            est=make_estimator(aid)
            try:
                labels=y.astype(str); counts=labels.value_counts()
                strat=labels if len(counts)>1 and counts.min()>=2 else None
                Xtr,Xte,ytr,yte=train_test_split(xy,y,test_size=.2,random_state=42,stratify=strat)
                est.fit(Xtr,ytr); pred=est.predict(Xte)
                metric={'metric':'MAE_holdout' if aid in REGRESSION else 'F1_macro_holdout','value':round(float(mean_absolute_error(yte,pred) if aid in REGRESSION else f1_score(yte.astype(str),pred.astype(str),average='macro')),3),'holdout_rows':len(yte)}
            except ValueError as exc:
                raise ValueError(f'{aid}: could not train from {col}: {exc}') from exc
            bundle={'id':aid,'name':row['name'],'model':est,'features':FEATURES,'training_source':Path(csv_path).name,'target_column':col}
        joblib.dump(bundle,MODEL_DIR/f'{aid.replace(".","_")}.joblib'); report.append({'id':aid,'name':row['name'],**metric})
    return report

def graph_result(aid,graph):
    if not isinstance(graph,dict): return None
    edges=graph.get('edges',[]); nodes=graph.get('nodes',{}); source=graph.get('source')
    if isinstance(nodes,list): nodes={n['id']:n.get('duration',1) for n in nodes}
    if not isinstance(nodes,dict) or not isinstance(edges,list) or not source: return None
    adjacency={str(k):[] for k in nodes}
    for edge in edges:
        if isinstance(edge,(list,tuple)) and len(edge)>=2:
            a,b=str(edge[0]),str(edge[1]); adjacency.setdefault(a,[]).append(b); adjacency.setdefault(b,[])
    source=str(source)
    if source not in adjacency: return None
    if aid=='4.10':
        reached=set(); stack=list(adjacency[source])
        while stack:
            node=stack.pop()
            if node in reached: continue
            reached.add(node); stack.extend(adjacency.get(node,[]))
        return (f'{len(reached)}_DOWNSTREAM_NODES','Nœuds impactés: '+(', '.join(sorted(reached)) if reached else 'aucun nœud aval'))
    visiting=set(); memo={}
    def longest(node):
        if node in visiting: raise ValueError('Le graphe contient un cycle; le chemin critique ne peut pas être calculé.')
        if node in memo: return memo[node]
        visiting.add(node); options=[longest(child) for child in adjacency.get(node,[])]
        tail=max(options,key=lambda x:x[0]) if options else (0,[])
        duration=float(nodes.get(node,1)); result=(duration+tail[0],[node]+tail[1]); visiting.remove(node); memo[node]=result; return result
    mins,path=longest(source)
    return (f'{mins:g}_MIN: '+' → '.join(path),f'Chemin le plus long depuis {source}: {" → ".join(path)} ({mins:g} min).')

def local_rules(aid,x,payload=None):
    if aid=='3.03': return ('BLOCK' if x['dependency_alert'] else 'ALLOW_WITH_SCAN', 'Règle locale: advisory connu présent.' if x['dependency_alert'] else 'Aucun advisory connu dans les entrées; le scan reste requis.')
    if aid=='3.04': return ('DRIFT' if x['env_delta']>.2 or x['config_drift'] else 'NO_DRIFT','Comparaison numérique à un seuil de démonstration (0.20).')
    if aid=='3.05': return ('REVIEW' if x['iac_risk'] or x['sensitive_files'] else 'NO_HIGH_RISK_SIGNAL','Contrôle de signaux IaC; remplacer par Checkov/tfsec et les vrais plans.')
    if aid=='3.12':
        ready=x['rollback_available'] and x['rollback_tested'] and x['schema_compatible']; return ('READY_FOR_REVIEW' if ready else 'NOT_READY', 'Tous les prérequis simulés sont vrais.' if ready else 'Au moins un prérequis de rollback manque.')
    if aid in ('4.09','4.10'):
        result=graph_result(aid,(payload or {}).get('pipeline_graph'))
        if result: return result
        if aid=='4.09': return (f'CRITICAL_PATH_CANDIDATE_{int(x["duration_min"]*(1+x["downstream_count"]*.08))}MIN','Sans graphe fourni: heuristique durée × nombre de dépendances. Fournis pipeline_graph pour le calcul DAG.')
        return (f'{int(x["downstream_count"])}_DOWNSTREAM_SERVICES','Sans graphe fourni: estimation à partir du nombre de dépendances.')
    return ('UNKNOWN','No rule defined')

def predict(aid,payload):
    x=normalize(payload); row=next((r for r in catalog() if r['id']==aid),None)
    if not row: raise ValueError('Unknown agent id: '+aid)
    if aid in RULES:
        pred,detail=local_rules(aid,x,payload); return {'id':aid,'bo':row['bo'],'status':row['status'],'name':row['name'],'mode':'rules/graph','prediction':pred,'detail':detail,'confidence':None,'warning':'Contrôle déterministe ou graphe exact; pas un modèle entraîné.'}
    path=MODEL_DIR/f'{aid.replace(".","_")}.joblib'
    if not path.exists(): raise FileNotFoundError('Models absent: lancez d’abord python train.py')
    b=joblib.load(path); model=b['model']; xx=matrix(x)
    if aid in UNSUPERVISED:
        core=model[-1]; transformed=model[:-1].transform(xx)
        if aid=='1.07':
            distances,indices=core.kneighbors(transformed); dist=float(distances[0][0]); pred='CLOSE_TRAINING_CASE' if dist<1.5 else 'NO_CLOSE_TRAINING_CASE'; conf=round(1/(1+dist),3)
        elif aid=='4.03': pred='ANOMALY' if core.predict(transformed)[0]<0 else 'NORMAL'; conf=round(float(-core.score_samples(transformed)[0]),3)
        else: pred=f'BEHAVIOR_CLUSTER_{int(core.predict(transformed)[0])}'; conf=None
    else:
        pred=model.predict(xx)[0].item() if hasattr(model.predict(xx)[0],'item') else model.predict(xx)[0]
        pred=round(float(pred),2) if aid in REGRESSION else str(pred)
        try: conf=round(float(max(model.predict_proba(xx)[0])),3) if hasattr(model,'predict_proba') else None
        except Exception: conf=None
    importance=[]
    core=model[-1] if hasattr(model,'steps') else model
    if hasattr(core,'feature_importances_'):
        order=np.argsort(core.feature_importances_)[::-1][:4]
        importance=[{'feature':FEATURES[i],'importance':round(float(core.feature_importances_[i]),3)} for i in order]
    result={'id':aid,'bo':row['bo'],'status':row['status'],'name':row['name'],'mode':row['mode'],'prediction':str(pred),'confidence':conf,'top_features':importance,'warning':'Modèle appris sur données synthétiques de démonstration; cette sortie ne constitue pas une prédiction sur vos pipelines.'}
    if aid=='1.07': result['nearest_training_row_indices']=[int(i) for i in indices[0]]
    return result

def evaluate_all(payload=None):
    results=[]
    sample={'severity':4,'duration_min':42,'retries':4,'changed_files':24,'module_failure_rate':.31,'dependency_alert':1,'config_drift':1,'coverage_pct':55,'rollback_available':1,'rollback_tested':0,'schema_compatible':1,'queue_growth':1,'downstream_count':6,'deploy_failures':3,'open_incidents':4,'error_rate':7,'iac_risk':1,'sla_minutes':60,'env_delta':.35,'sensitive_files':0,'test_fail_rate':.32,'security_criticality':4,'workers_busy':.8}
    sample.update(payload or {})
    for row in catalog(): results.append(predict(row['id'],sample))
    return results
