"""Pre-run feature construction with explicit timestamp availability."""
from collections import Counter, deque
import hashlib
import math
import numpy as np
import pandas as pd

FEATURES = ['files_changed', 'commit_size', 'additions', 'deletions', 'num_parents',
            'is_merge', 'message_length', 'trigger_hour', 'trigger_weekday',
            'previous_failure_rate', 'previous_failures', 'previous_runs', 'previous_duration']
POST_RUN = ['duration', 'updated_at', 'conclusion', 'status', 'node_id', 'run_number',
            'time_since_last_commit', 'timestamp', 'author_email', 'committer_email',
            'actor_login', 'triggering_actor_login', 'author_name', 'committer_name']


def partition(repo, trigger, low, high):
    bucket = int(hashlib.sha256(str(repo).encode()).hexdigest()[:8], 16) % 100
    if trigger < low and bucket < 70:
        return 'train'
    if low <= trigger < high and 70 <= bucket < 85:
        return 'val'
    if trigger >= high and bucket >= 85:
        return 'test'
    return 'excluded_by_split'


def build_frame(csv_path):
    use = ['run_id', 'repo', 'repo_name', 'commit_sha', 'head_sha', 'conclusion',
           'created_at', 'updated_at', 'committed_date', 'commit_date', 'duration',
           'additions', 'deletions', 'total_churn', 'files_modified', 'num_parents',
           'msg_len', 'is_merge', 'workflow_id', 'run_attempt']
    raw = pd.read_csv(csv_path, usecols=lambda x: x in use, low_memory=False)
    audit = {'raw_rows': len(raw), 'raw_columns': list(raw), 'label_counts_raw': {str(k) if pd.notna(k) else 'MISSING': int(v) for k, v in raw['conclusion'].value_counts(dropna=False).items()},
             'features': FEATURES, 'explicitly_not_model_features': POST_RUN,
             'timestamp_policy': 'created_at decision; updated_at upper bound on prior label availability',
             'workflow_jobs_steps_not_available_before_run': True}
    frame = raw.copy()
    frame['repo'] = frame['repo'].fillna(frame.get('repo_name'))
    frame['commit_sha'] = frame['commit_sha'].fillna(frame.get('head_sha'))
    frame['trigger'] = pd.to_datetime(frame['created_at'], utc=True, errors='coerce', format='mixed')
    frame['finished'] = pd.to_datetime(frame['updated_at'], utc=True, errors='coerce', format='mixed')
    frame['committed'] = pd.to_datetime(frame['committed_date'].fillna(frame.get('commit_date')), utc=True, errors='coerce', format='mixed')
    frame['label'] = frame['conclusion'].map({'success': 0, 'failure': 1, 'failed': 1})
    good = frame['label'].notna() & frame['trigger'].notna() & frame['repo'].notna() & frame['commit_sha'].str.fullmatch(r'[0-9a-fA-F]{40}', na=False)
    audit['missing_label_repo_timestamp_or_sha_excluded'] = int((~good).sum())
    frame = frame[good].copy()
    # A run ID is the observation key; identical duplicates collapse, conflicting ones exclude.
    frame['observation_key'] = frame['repo'].astype(str) + ':' + frame['run_id'].astype(str)
    conflicting = frame.groupby('observation_key')['label'].nunique()
    conflicting = set(conflicting[conflicting > 1].index)
    audit['conflicting_run_ids'] = len(conflicting)
    frame = frame[~frame['observation_key'].isin(conflicting)]
    old = len(frame); frame = frame.drop_duplicates('observation_key', keep='first')
    audit['duplicate_runs_removed'] = old - len(frame)
    frame = frame.sort_values(['trigger', 'repo', 'observation_key']).reset_index(drop=True)
    # Commit-derived metrics need the commit to exist by the trigger timestamp.
    commit_known = frame['committed'].notna() & (frame['committed'] <= frame['trigger'])
    for target, source in [('files_changed', 'files_modified'), ('commit_size', 'total_churn'),
                           ('message_length', 'msg_len'), ('num_parents', 'num_parents'),
                           ('additions', 'additions'), ('deletions', 'deletions')]:
        frame[target] = pd.to_numeric(frame[source], errors='coerce').where(commit_known)
        frame.loc[frame[target] < 0, target] = np.nan
    frame['is_merge'] = frame['is_merge'].map(lambda v: 1.0 if str(v).lower() == 'true' else 0.0 if str(v).lower() == 'false' else np.nan).where(commit_known)
    frame['trigger_hour'] = frame['trigger'].dt.hour
    frame['trigger_weekday'] = frame['trigger'].dt.dayofweek
    historical = {key: np.full(len(frame), np.nan) for key in ('previous_failure_rate', 'previous_failures', 'previous_runs', 'previous_duration')}
    historical_contributions = 0
    for _, group in frame.groupby('repo', sort=True):
        completed = group[group['finished'].notna() & (group['finished'] >= group['trigger'])].sort_values(['finished', 'observation_key'])
        items = list(completed.itertuples()); pointer = 0; recent = deque(maxlen=20)
        for row in group.itertuples():
            while pointer < len(items) and items[pointer].finished <= row.trigger:
                prior = items[pointer]; pointer += 1
                # Never admit the queried run even under an impossible zero-duration timestamp.
                if prior.trigger < row.trigger:
                    recent.append(prior)
            if recent:
                failures = sum(int(r.label) for r in recent)
                historical['previous_failure_rate'][row.Index] = failures / len(recent)
                historical['previous_failures'][row.Index] = failures
                historical['previous_runs'][row.Index] = len(recent)
                # Duration is used only for those prior finished runs.
                durations = [float(r.duration) for r in list(recent)[-10:]
                             if pd.notna(r.duration) and math.isfinite(float(r.duration)) and float(r.duration) >= 0]
                if durations:
                    historical['previous_duration'][row.Index] = float(np.median(durations))
                historical_contributions += 1
    for key, values in historical.items():
        frame[key] = values
    unique_times = frame['trigger'].drop_duplicates().sort_values()
    low, high = unique_times.iloc[int(len(unique_times) * .70)], unique_times.iloc[int(len(unique_times) * .85)]
    frame['partition'] = [partition(r.repo, r.trigger, low, high) for r in frame.itertuples()]
    frame['content_id'] = [hashlib.sha256((r.observation_key + ':' + r.commit_sha).encode()).hexdigest() for r in frame.itertuples()]
    frame[FEATURES] = frame[FEATURES].replace([np.inf, -np.inf], np.nan)
    audit.update(clean_rows=len(frame), projects=int(frame['repo'].nunique()), historical_feature_rows=historical_contributions,
                 missing_commit_timestamp_features_masked=int((~commit_known).sum()),
                 temporal_cutoffs=[low.isoformat(), high.isoformat()],
                 partition_counts=frame['partition'].value_counts().to_dict(),
                 missing_feature_counts={key: int(frame[key].isna().sum()) for key in FEATURES})
    parts = {}
    for split, cap in [('train', 50000), ('val', 20000), ('test', 20000)]:
        parts[split] = frame[frame['partition'] == split].head(cap).copy()
    audit['used_counts'] = {key: len(value) for key, value in parts.items()}
    projects = {key: set(value['repo']) for key, value in parts.items()}
    assert not (projects['train'] & projects['val'] or projects['train'] & projects['test'] or projects['val'] & projects['test'])
    audit['project_overlap'] = False
    audit['commit_overlap'] = {a + '_' + b: len(set(parts[a]['commit_sha']) & set(parts[b]['commit_sha']))
                               for a, b in [('train', 'val'), ('train', 'test'), ('val', 'test')]}
    if any(audit['commit_overlap'].values()):
        # No score may be computed on an overlapping commit corpus.
        raise ValueError('cross_project_commit_overlap_requires_dataset_review')
    return parts, audit
