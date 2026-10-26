"""Save the requested classical baseline after reproducing its validation spans."""
import argparse
import json
import pickle
from pathlib import Path
from training_kaggle.extraction101_eval_common import load_dev,sha
from training_kaggle.evaluate_extraction101_baselines import fit_lr,predict_lr

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--data',required=True);ap.add_argument('--artifacts',required=True)
    a=ap.parse_args();out=Path(a.artifacts)/'baselines';path=out/'tfidf-lr-frozen.pkl'
    if path.exists():raise FileExistsError(path)
    dev,manifest=load_dev(a.data);vectorizer,model,fit_info=fit_lr(dev['train'])
    previous=[json.loads(line) for line in (out/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
    expected={r['id']:r['predicted_span'] for r in previous if r['scope']=='val' and r['method']=='tfidf_logistic_lines'}
    matches={r['id']:list(predict_lr(r,vectorizer,model))==expected[r['id']] for r in dev['val']}
    assert all(matches.values())
    baseline=json.loads((out/'results.json').read_text(encoding='utf-8'))
    with path.open('xb') as f:pickle.dump({'vectorizer':vectorizer,'model':model,'tail_n':baseline['tail_n_val'],
        'train_sha256':manifest['files']['train.jsonl']['sha256'],'source_sha256':sha('training_kaggle/evaluate_extraction101_baselines.py')},f,protocol=5)
    report={'classical_baseline_only':True,'llm_training':False,'test_opened':False,'validation_spans_reproduced':matches,
            'pickle_sha256':sha(path),'fit':fit_info,'note':'Only load this locally produced pickle after checking its hash.'}
    (out/'frozen-baseline-manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'validation_spans_reproduced':len(matches),'all_match':all(matches.values()),'pickle_sha256':sha(path)},indent=2))

if __name__=='__main__':main()
