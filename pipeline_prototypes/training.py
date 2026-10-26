"""Four fixed pre-run classifiers; calibration/selection on disjoint val halves."""
import argparse
import importlib.metadata
import json
from pathlib import Path
import pickle
import time
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (precision_score, recall_score, f1_score, roc_auc_score,
                            average_precision_score, precision_recall_curve, auc, brier_score_loss, confusion_matrix)
from .common import save, sha
from .preprocessing import build_frame, FEATURES
from .fetch_gadfpd import SHA


def metrics(y, probabilities):
    y = np.asarray(y, dtype=int); probabilities = np.asarray(probabilities, dtype=float)
    predicted = probabilities >= .5
    precision, recall, _ = precision_recall_curve(y, probabilities)
    bins = []
    for indices in np.array_split(np.argsort(probabilities), min(10, len(y))):
        if len(indices):
            bins.append({'n': len(indices), 'mean_probability': float(probabilities[indices].mean()), 'observed_failure_fraction': float(y[indices].mean())})
    return {'precision': float(precision_score(y, predicted, zero_division=0)),
            'recall': float(recall_score(y, predicted, zero_division=0)),
            'f1': float(f1_score(y, predicted, zero_division=0)),
            'roc_auc': float(roc_auc_score(y, probabilities)) if len(set(y)) > 1 else None,
            'pr_auc_ap': float(average_precision_score(y, probabilities)), 'pr_auc_trapezoid': float(auc(recall, precision)),
            'brier': float(brier_score_loss(y, probabilities)), 'confusion_matrix_tn_fp_fn_tp': confusion_matrix(y, predicted, labels=[0, 1]).tolist(),
            'cases': len(y), 'failure_cases': int(y.sum()), 'calibration_bins': bins}


def models(y):
    ratio = float((y == 0).sum() / (y == 1).sum())
    yield 'logistic', LogisticRegression(class_weight='balanced', max_iter=1000, random_state=42)
    yield 'random_forest', RandomForestClassifier(n_estimators=120, max_depth=12, min_samples_leaf=5, class_weight='balanced', random_state=42, n_jobs=1)
    from xgboost import XGBClassifier
    yield 'xgboost', XGBClassifier(n_estimators=120, max_depth=6, learning_rate=.05, scale_pos_weight=ratio, random_state=42, n_jobs=1, eval_metric='logloss', verbosity=0)
    from lightgbm import LGBMClassifier
    yield 'lightgbm', LGBMClassifier(n_estimators=120, max_depth=6, num_leaves=31, learning_rate=.05, class_weight='balanced', random_state=42, n_jobs=1, verbosity=-1)


def bootstrap_projects(frame, model_probabilities, baseline, draws=1000):
    rng = np.random.default_rng(42); projects = sorted(set(frame['repo']))
    groups = {p: np.flatnonzero(frame['repo'].to_numpy() == p) for p in projects}
    samples = []
    y = frame['label'].to_numpy(dtype=int)
    for _ in range(draws):
        chosen = np.concatenate([groups[p] for p in rng.choice(projects, len(projects), replace=True)])
        if len(set(y[chosen])) < 2:
            continue
        samples.append(average_precision_score(y[chosen], model_probabilities[chosen]) - average_precision_score(y[chosen], baseline[chosen]))
    return {'metric': 'paired_average_precision_difference_vs_constant', 'project_clusters': len(projects), 'valid_draws': len(samples),
            'ci95': np.quantile(samples, [.025, .975]).tolist() if samples else None,
            'limit': 'few projects and same source mixture; not proof of transfer to this application'}


def train(csv, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    if sha(csv) != SHA:
        raise ValueError('unverified_raw_dataset_hash')
    parts, audit = build_frame(csv)
    save(out / 'dataset-audit.json', audit)
    for name, frame in parts.items():
        frame[['content_id', 'repo', 'commit_sha', 'trigger', 'partition', 'label'] + FEATURES].to_json(out / (name + '.jsonl'), orient='records', lines=True, date_format='iso')
    if len(parts['train']) < 200 or any(len(frame) < 20 or frame['label'].nunique() < 2 for frame in parts.values()):
        save(out / 'blocked.json', {'status': 'needs_data', 'reason': 'minimum_200_train_and_20_per_holdout_two_classes', 'counts': audit['used_counts']})
        return
    train_frame, val, test = parts['train'], parts['val'], parts['test']
    middle = len(val) // 2; calibration, selection = val.iloc[:middle], val.iloc[middle:]
    if min(calibration['label'].nunique(), selection['label'].nunique()) < 2:
        save(out / 'blocked.json', {'status': 'needs_data', 'reason': 'validation_halves_missing_a_class'}); return
    x = train_frame[FEATURES]; y = train_frame['label'].astype(int)
    scores, trained = {}, {}
    versions = {name: importlib.metadata.version(name) for name in ('scikit-learn', 'numpy', 'pandas', 'xgboost', 'lightgbm', 'shap')}
    for name, classifier in models(y):
        tick = time.perf_counter()
        pipeline = Pipeline([('impute', SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True)),
                             ('scale', StandardScaler()), ('model', classifier)])
        pipeline.fit(x, y)
        # FrozenEstimator keeps training fixed; only sigmoid parameters see calibration half.
        try:
            from sklearn.frozen import FrozenEstimator
            calibrated = CalibratedClassifierCV(FrozenEstimator(pipeline), method='sigmoid')
        except ImportError:
            calibrated = CalibratedClassifierCV(pipeline, method='sigmoid', cv='prefit')
        calibrated.fit(calibration[FEATURES], calibration['label'].astype(int))
        prob = calibrated.predict_proba(selection[FEATURES])[:, 1]
        scores[name] = {'validation_selection': metrics(selection['label'], prob), 'duration_s': time.perf_counter() - tick}
        trained[name] = calibrated
        print(json.dumps({'model': name, **scores[name]}, default=str), flush=True)
    winner = max(scores, key=lambda n: (scores[n]['validation_selection']['pr_auc_ap'], scores[n]['validation_selection']['f1'], -list(scores).index(n)))
    model = trained[winner]
    # Sole final test evaluation after winner is fixed. No second model selection on test.
    probability = model.predict_proba(test[FEATURES])[:, 1]
    constant = np.full(len(test), float(y.mean()))
    history_baseline = test['previous_failure_rate'].fillna(float(y.mean())).to_numpy()
    final = {'status': 'prototype', 'seed': 42, 'source_sha256': SHA, 'license': 'CC-BY-4.0', 'features': FEATURES,
             'selected_model': winner, 'selection_rule': 'validation AP, then F1, then model order',
             'validation_candidates': scores, 'test': metrics(test['label'], probability),
             'test_constant_prior': metrics(test['label'], constant), 'test_previous_observable_rate': metrics(test['label'], history_baseline),
             'paired_bootstrap': bootstrap_projects(test, probability, constant), 'versions': versions,
             'probability_calibration': 'sigmoid fitted first chronological half val, selection on second',
             'training_rows': len(train_frame), 'test_evaluated_once': True,
             'limitations': ['mixed GHA/Travis sources', 'metadata updated_at is conservative availability proxy', 'no production probability guarantee']}
    bundle = {'model': model, 'features': FEATURES, 'metadata': final}
    with (out / 'model.pkl').open('xb') as handle:
        pickle.dump(bundle, handle, protocol=5)
    save(out / 'evaluation.json', final)
    test[['content_id', 'repo']].assign(failure_probability=probability, label=test['label'].to_numpy()).to_json(out / 'test-predictions.jsonl', orient='records', lines=True)
    try:
        import shap
        background = x.head(100).copy(); example = test[FEATURES].head(10).copy()
        background = background.fillna(background.median()).fillna(0)
        example = example.fillna(background.median()).fillna(0)
        explanation = shap.Explainer(lambda a: model.predict_proba(__import__('pandas').DataFrame(a, columns=FEATURES))[:, 1], background,
                                     algorithm='permutation', seed=42)(example, max_evals=2 * len(FEATURES) + 1)
        save(out / 'shap.json', {'method': 'permutation_probability_output', 'features': FEATURES, 'values': explanation.values.tolist(),
                                'base_values': explanation.base_values.tolist(), 'data': example.to_dict('records'), 'meaning': 'model associations, not causes'})
    except Exception as exc:
        save(out / 'shap-blocked.json', {'status': 'not_executed', 'error_type': type(exc).__name__})
    save(out / 'manifest.json', {'files': {p.name: sha(p) for p in out.iterdir() if p.is_file()}, 'source_sha256': SHA})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--csv', required=True); parser.add_argument('--out', required=True)
    args = parser.parse_args(); train(args.csv, args.out)
