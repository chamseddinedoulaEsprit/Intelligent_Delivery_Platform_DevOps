"""Token-preflight and package the two newly admitted selected profiles."""
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parent / 'local-tools/iac-parser'))
from training_kaggle.profile_campaign import package, sha
from training_kaggle.preflight_profile_tokens import preflight


def main():
    data = Path('training_kaggle/datasets/selected-next-public-v3-20261012')
    results = []
    for profile in ('3.05', '4.04'):
        destination = Path('training_kaggle') / ('submission-profile-' + profile.replace('.', '-') + '-public-v1-20261012')
        package(data / profile, profile, destination, 'chamsdl', benchmark='public_tool_source')
        token_report = preflight(data / profile, destination / 'token-preflight.json',
                                 'training_kaggle/local-tools/qwen3-tokenizer-cdbee75')
        if not token_report['passed']:
            raise ValueError('Prompt budget exceeded: ' + profile)
        results.append({'profile': profile, 'package': str(destination), 'passed': True,
                        'max_prompt_tokens': token_report['max_prompt_tokens'],
                        'notebook_sha256': sha(destination / 'training.ipynb')})
    print(json.dumps({'prepared_at': datetime.now(timezone.utc).isoformat(), 'profiles': results}, indent=2))


if __name__ == '__main__':
    main()
