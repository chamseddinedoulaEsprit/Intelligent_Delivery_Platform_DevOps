"""Exploratory baselines, project CV and project bootstrap; never reads test."""
import argparse
import json
import random
import re
import importlib.metadata
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from training_kaggle.extraction101_eval_common import load_dev,lines,line_span,score,summary,sha,SEED

NS=(1,2,3,5,8,10,15,20,30,50,80)
ERROR=re.compile(r'error|fatal|exception|failed|failure|panic|traceback|cannot|could not',re.I)
def tail(row,n):
    ls=lines(row['input']['log']);return line_span(row['input']['log'],max(1,len(ls)-n+1),len(ls))
def first_error(row):
    for i,(_,_,text) in enumerate(lines(row['input']['log']),1):
        if ERROR.search(text):return line_span(row['input']['log'],i,i)
    return None
def oracle_lines(row):
    g=row['target']['decisive_excerpt_span'];ls=lines(row['input']['log'])
    indices=[i for i,(s,e,_) in enumerate(ls,1) if max(s,g['start'])<min(e,g['end'])]
    return line_span(row['input']['log'],min(indices),max(indices))
def choose_n(rows):
    results=[]
    for n in NS:
        metrics=[score(r,tail(r,n)) for r in rows]
        results.append({'n':n,'char_f1':np.mean([m['char_f1'] for m in metrics]).item(),
                        'exact_span':np.mean([m['exact_span'] for m in metrics]).item()})
    chosen=max(results,key=lambda r:(r['char_f1'],r['exact_span'],-r['n']))['n']
    return chosen,results
def fit_lr(rows):
    text=[];labels=[]
    for r in rows:
        g=r['target']['decisive_excerpt_span']
        for s,e,t in lines(r['input']['log']):
            text.append(t);labels.append(int(max(s,g['start'])<min(e,g['end'])))
    vectorizer=TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=30000,sublinear_tf=True)
    x=vectorizer.fit_transform(text)
    lr=LogisticRegression(C=1,class_weight='balanced',max_iter=1000,random_state=SEED)
    lr.fit(x,labels)
    return vectorizer,lr,{'training_lines':len(text),'positive_lines':sum(labels),'vocabulary_size':len(vectorizer.vocabulary_),
                         'solver_iterations':[int(x) for x in lr.n_iter_]}
def predict_lr(row,vectorizer,lr):
    ls=lines(row['input']['log']);prob=lr.predict_proba(vectorizer.transform([t for _,_,t in ls]))[:,1]
    best=int(prob.argmax());a=b=best
    if prob[best]>=.5:
        while a>0 and prob[a-1]>=.5:a-=1
        while b+1<len(ls) and prob[b+1]>=.5:b+=1
    return line_span(row['input']['log'],a+1,b+1)
def record(row,span,method,scope,fold=None):
    return {'id':row['id'],'project':row['project'],'original_partition':row['partition'],'scope':scope,
            'fold':fold,'method':method,'predicted_span':list(span) if span else None,'metrics':score(row,span)}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--data',required=True);ap.add_argument('--out',required=True)
    args=ap.parse_args();out=Path(args.out);out.mkdir(parents=True,exist_ok=False)
    dev,manifest=load_dev(args.data);both=dev['train']+dev['val'];predictions=[]
    n,grid=choose_n(dev['val']);vec,lr,training=fit_lr(dev['train'])
    for r in dev['val']:
        for method,pred in [('tail_N_selected_on_val',tail(r,n)),('first_error_line',first_error(r)),
                            ('tfidf_logistic_lines',predict_lr(r,vec,lr)),('oracle_line_envelope',oracle_lines(r))]:
            predictions.append(record(r,pred,method,'val'))
    groups=sorted(set(r['project'] for r in both));random.Random(SEED).shuffle(groups)
    folds={p:i%5 for i,p in enumerate(groups)};fold_details=[]
    for fold in range(5):
        outer_train=[r for r in both if folds[r['project']]!=fold];outer_val=[r for r in both if folds[r['project']]==fold]
        inner_groups=sorted(set(r['project'] for r in outer_train));random.Random(SEED+fold).shuffle(inner_groups)
        selection=set(inner_groups[:max(1,int(.2*len(inner_groups)))])
        chosen,inner_grid=choose_n([r for r in outer_train if r['project'] in selection])
        v,m,fit_info=fit_lr(outer_train)
        fold_details.append({'fold':fold,'train_cases':len(outer_train),'heldout_cases':len(outer_val),
                             'train_projects':sorted(set(r['project'] for r in outer_train)),
                             'heldout_projects':sorted(set(r['project'] for r in outer_val)),
                             'inner_selection_projects':sorted(selection),'tail_n':chosen,'inner_grid':inner_grid,'lr':fit_info})
        assert not {r['project'] for r in outer_train}&{r['project'] for r in outer_val}
        for r in outer_val:
            for method,pred in [('tail_N_selected_inner_projects',tail(r,chosen)),('first_error_line',first_error(r)),
                                ('tfidf_logistic_lines',predict_lr(r,v,m)),('oracle_line_envelope',oracle_lines(r))]:
                predictions.append(record(r,pred,method,'cv_oof',fold))
        print(f'Completed project fold {fold+1}/5',flush=True)
    results={scope:{method:summary([r for r in predictions if r['scope']==scope and r['method']==method])
                    for method in sorted(set(r['method'] for r in predictions if r['scope']==scope))} for scope in ('val','cv_oof')}
    result={'status':'exploratory_never_demonstrated','tail_n_val':n,'tail_selection_val_optimistic':True,
            'tail_val_grid':grid,'final_lr_training':training,'folds':fold_details,'project_fold_map':folds,
            'results':results,'classification_rules':{'status':'not_applicable_no_span','source':'delivery_agents/operations.py',
                'sha256':sha('delivery_agents/operations.py'),'reason':'classify returns decision and log IDs, not an extraction span'},
            'input_hashes':{s:manifest['files'][s+'.jsonl']['sha256'] for s in ('train','val')},
            'sealed_test_hash_from_manifest_only':manifest['files']['test.jsonl']['sha256'],'test_opened':False,
            'versions':{p:importlib.metadata.version(p) for p in ('numpy','scipy','scikit-learn')},'seed':SEED}
    (out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    with (out/'predictions.jsonl').open('x',encoding='utf-8') as f:
        for r in predictions:f.write(json.dumps(r,ensure_ascii=False)+'\n')
    print(json.dumps({'tail_n':n,'val':{k:{m:v[m]['mean'] for m in ('exact_span','char_f1','gold_contained')} for k,v in results['val'].items()},
                      'cv':{k:{m:v[m]['mean'] for m in ('exact_span','char_f1','gold_contained')} for k,v in results['cv_oof'].items()}},indent=2))

if __name__=='__main__':main()
