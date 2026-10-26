"""Audit and submit admitted selected profiles, preserving every previous run.

Missing corpora are explicit blockers, never synthetic replacements or uploads.
No evaluation-only or reserved datasets are discovered or opened automatically.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from training_kaggle.profile_campaign import SELECTED, admit, config, package, sha, submit


def audit_entry(entry, workspace):
    root = Path(workspace).resolve()
    profile = entry['profile_id']
    result = {'profile_id': profile, 'status': 'blocked', 'training_executed': False}
    if not entry.get('data'):
        result['reason'] = entry.get('missing', 'No verified corpus registered')
        return result
    def within(path):
        resolved = (root / path).resolve()
        if not resolved.is_relative_to(root):
            raise ValueError('Artifact outside workspace')
        return resolved
    data = within(entry['data'])
    parts = admit(data, profile, tool_distillation=entry.get('tool_distillation', False),
                  benchmark=entry.get('benchmark', False))
    preflight_path = within(entry['token_preflight'])
    report = json.loads(preflight_path.read_text(encoding='utf-8'))
    cfg = config(profile)
    if report.get('passed') is not True or report.get('model_loaded') is not False:
        raise ValueError('Missing successful tokenizer-only preflight')
    if report.get('model') != cfg['model'] or report.get('revision') != cfg['revision']:
        raise ValueError('Wrong tokenizer revision')
    for split, rows in parts.items():
        if report['data_sha256'].get(split) != sha(data / (split + '.jsonl')):
            raise ValueError('Stale token report')
        lengths = [r for r in report['rows'] if r['split'] == split]
        if {r['sample_id'] for r in lengths} != {r['sample_id'] for r in rows} or len(lengths) != len(rows):
            raise ValueError('Incomplete token measurements')
        for measured in lengths:
            if measured['prompt_tokens'] <= 2:
                raise ValueError('Invalid historical token counting report')
            if measured['prompt_tokens'] + cfg['max_new_tokens'] > cfg['max_length'] or measured['conversation_tokens'] > cfg['max_length']:
                raise ValueError('Token budget exceeded')
    result.update(status='ready', data=str(data),
        rows={s: len(r) for s, r in parts.items()},
        data_sha256=report['data_sha256'], token_report_sha256=sha(preflight_path))
    if entry.get('existing_package'):
        previous = within(entry['existing_package'])
        preparation = json.loads((previous / 'PREPARATION.json').read_text(encoding='utf-8'))
        if preparation['profile_id'] != profile or preparation['data_sha256'] != report['data_sha256']:
            raise ValueError('Existing package belongs to different corpus/profile')
        if sha(previous / 'training.ipynb') != preparation['notebook_sha256']:
            raise ValueError('Existing notebook changed')
        if (previous / 'SUBMISSION.json').exists():
            result.update(status='already_submitted_do_not_duplicate',
                submission_record=str(previous / 'SUBMISSION.json'), training_executed='unknown')
    return result


def run(registry, out, workspace, submit_ready=False):
    registry, out = Path(registry), Path(out)
    entries = json.loads(registry.read_text(encoding='utf-8'))['profiles']
    identities = [e['profile_id'] for e in entries]
    if len(identities) != len(set(identities)) or set(identities) != set(SELECTED):
        raise ValueError('Registry must cover exactly the current 16 selected profiles')
    out.mkdir(parents=True, exist_ok=False)
    results = []
    for entry in entries:
        try:
            result = audit_entry(entry, workspace)
        except (ValueError, KeyError, FileNotFoundError) as error:
            result = {'profile_id': entry['profile_id'], 'status': 'blocked',
                      'reason': str(error), 'training_executed': False}
        if result['status'] == 'ready' and submit_ready:
            destination = out / ('profile-' + entry['profile_id'].replace('.', '-'))
            package(result['data'], entry['profile_id'], destination,
                    'chamsdl', tool_distillation=entry.get('tool_distillation', False),
                    benchmark=entry.get('benchmark', False))
            try:
                result['submission'] = submit(destination)
                result.update(status='submitted_execution_not_verified', training_executed='unknown')
            except Exception as error:
                result.update(status='submission_failed_inspect_before_retry', reason=str(error))
        results.append(result)
        # Persist each outcome before the next profile/network operation.
        report = {'created_at': datetime.now(timezone.utc).isoformat(),
                  'registry_sha256': sha(registry), 'submit_ready': submit_ready,
                  'expert_validated': False, 'profiles': results}
        (out / 'campaign-status.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'SHA256.json').write_text(json.dumps({str(p.relative_to(out)): sha(p)
        for p in sorted(out.rglob('*')) if p.is_file()}, indent=2), encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--workspace', default='.')
    parser.add_argument('--submit-ready', action='store_true')
    args = parser.parse_args()
    report = run(args.registry, args.out, args.workspace, args.submit_ready)
    print(json.dumps({'profiles': len(report['profiles']), 'statuses': {
        status: sum(r['status'] == status for r in report['profiles'])
        for status in sorted({r['status'] for r in report['profiles']})}}, indent=2))
