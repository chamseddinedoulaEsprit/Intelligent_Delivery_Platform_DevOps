"""Independent anomaly localization baseline on existing raw RCAEval telemetry.

No case ID, folder name or fault label is supplied to scoring. Injection time is
used as benchmark-provided incident onset, not a deployable onset detector.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import time
import numpy as np
import pandas as pd
from .common import ROOT, save, sha


def rank_metrics(frame, onset):
    before = frame[(frame['time'] >= onset - 300) & (frame['time'] < onset)]
    after = frame[(frame['time'] >= onset) & (frame['time'] < onset + 300)]
    if len(before) < 10 or len(after) < 10:
        raise ValueError('baseline_and_incident_windows_require_10_observations')
    scored = []
    for column in frame:
        if column == 'time': continue
        baseline = pd.to_numeric(before[column], errors='coerce').replace([np.inf, -np.inf], np.nan).dropna()
        incident = pd.to_numeric(after[column], errors='coerce').replace([np.inf, -np.inf], np.nan).dropna()
        if len(baseline) < 10 or len(incident) < 10: continue
        median = float(baseline.median()); mad = float((baseline - median).abs().median())
        change = abs(float(incident.median()) - median)
        # Zero-MAD metrics use relative change, never infinite evidence.
        score = change / (1.4826 * mad if mad > 0 else max(abs(median), 1.0))
        service = column.rsplit('_', 1)[0]
        scored.append({'metric': column, 'service': service, 'score': score,
                       'baseline_median': median, 'incident_median': float(incident.median()),
                       'evidence_id': 'METRIC-' + str(len(scored) + 1).zfill(3)})
    return sorted(scored, key=lambda r: (-r['score'], r['metric']))


def evaluate(index, telemetry_root, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    cases = pd.read_parquet(index)
    results = []; excluded = []; tick = time.perf_counter()
    for case in cases.itertuples():
        path = Path(telemetry_root) / case.case / 'metrics.parquet'
        if not path.is_file():
            excluded.append({'case': case.case, 'reason': 'telemetry_not_present_locally'}); continue
        try:
            ranked = rank_metrics(pd.read_parquet(path), case.inject_time)
        except Exception as exc:
            excluded.append({'case': case.case, 'reason': type(exc).__name__}); continue
        services = list(dict.fromkeys(row['service'] for row in ranked))
        position = services.index(case.root_cause_service) + 1 if case.root_cause_service in services else None
        results.append({'case': case.case, 'system': case.system, 'target_service': case.root_cause_service,
                        'service_rank': position, 'top1': position == 1, 'top3': position is not None and position <= 3,
                        'reciprocal_rank': 1 / position if position else 0., 'metric_source_sha256': sha(path),
                        'hypothesis_only': True, 'ranked_metric_evidence': ranked[:10]})
    if not results:
        save(out / 'blocked.json', {'status': 'needs_data', 'missing': 'raw_metrics_for_index_cases'}); return
    aggregate = lambda rows: {'cases': len(rows), 'top1': sum(r['top1'] for r in rows) / len(rows),
                               'top3': sum(r['top3'] for r in rows) / len(rows),
                               'mrr': sum(r['reciprocal_rank'] for r in rows) / len(rows)}
    summary = {'status': 'prototype', 'method': 'fixed_robust_univariate_anomaly_baseline', 'all': aggregate(results),
               'by_system': {system: aggregate([r for r in results if r['system'] == system]) for system in sorted({r['system'] for r in results})},
               'index_sha256': sha(index), 'duration_s': time.perf_counter() - tick, 'evaluated_cases': results,
               'excluded_cases': excluded, 'learning': False, 'llm_training': False,
               'limits': ['subset already present in repository, not representative independent test',
                          'injection onset supplied by benchmark', 'no explanation annotations',
                          'only metric localization evaluated, no causal type or causal confidence evaluated']}
    save(out / 'evaluation.json', summary)
    save(out / 'manifest.json', {'files': {p.name: sha(p) for p in out.iterdir() if p.is_file()}})


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--index', required=True); p.add_argument('--telemetry-root', required=True); p.add_argument('--out', required=True)
    a = p.parse_args(); evaluate(a.index, a.telemetry_root, a.out)
