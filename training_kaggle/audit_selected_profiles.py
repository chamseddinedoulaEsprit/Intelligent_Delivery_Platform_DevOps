"""Execute selected specialist fixtures only; never model/business evaluation."""
import argparse
import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from delivery_agents.catalog import SPECS
from delivery_agents.examples import example
from delivery_agents.operations import compute
from training_kaggle.profile_campaign import SELECTED

EXPECTED = {'1.01': 'configuration', '1.02': 'scored', '1.07': 'retrieved',
    '1.04': 'suspected_flaky', '2.01': 'bounded', '2.02': 'evidence_dossier',
    '2.03': 'localized', '2.08': 'ranked', '3.05': 'misconfiguration', '3.06': 'coverage_gaps',
    '3.03': 'blocked', '3.04': 'differences', '4.09': 'critical_path',
    '4.02': 'propagated', '4.03': 'anomaly_signal', '4.04': 'descriptive'}


def audit(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    results = []
    for profile_id in SELECTED:
        payload = example(profile_id)
        before = copy.deepcopy(payload)
        try:
            result = compute(profile_id, payload)
            absent = compute(profile_id, {})
            checks = {'expected_fixture_decision': result.get('decision') == EXPECTED[profile_id],
                'execution_forbidden': result.get('authorizes_execution') is False,
                'input_unchanged': payload == before,
                'missing_input_refused': absent.get('status') == 'needs_data'}
            row = {'profile_id': profile_id, 'name': SPECS[profile_id].name,
                   'checks': checks, 'passed': all(checks.values()),
                   'specialist_result': result, 'missing_input_result': absent}
        except Exception as error:
            row = {'profile_id': profile_id, 'name': SPECS[profile_id].name,
                   'passed': False, 'error_type': type(error).__name__, 'error': str(error)}
        results.append(row)
    report = {'executed_at': datetime.now(timezone.utc).isoformat(), 'scope': '16 selected profiles only',
              'source': 'fictional_presentation_fixture', 'model_generation_executed': False,
              'qlora_training_executed': False, 'expert_validated': False,
              'business_accuracy': 'not_evaluated', 'passed': sum(r['passed'] for r in results),
              'total': len(results), 'results': results}
    path = out / 'technical-audit.json'
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'SHA256.json').write_text(json.dumps({'technical-audit.json': hashlib.sha256(path.read_bytes()).hexdigest()}, indent=2), encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    result = audit(parser.parse_args().out)
    print(json.dumps({k: v for k, v in result.items() if k != 'results'}, indent=2))
    if result['passed'] != result['total']:
        raise SystemExit(1)
