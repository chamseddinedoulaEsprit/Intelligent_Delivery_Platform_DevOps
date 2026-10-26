"""Find final adapters under Kaggle's nested notebook mount directories."""
import json
from pathlib import Path


def resolve(root, slug):
    root = Path(root)
    configs = sorted(root.rglob('adapter_config.json'))
    # Final exported adapter only: never select a Trainer checkpoint.
    final = [p for p in configs if p.parent.name == 'adapter'
             and (p.parent/'adapter_model.safetensors').is_file()]
    matches = [p for p in final if slug in p.relative_to(root).parts]
    if len(matches) != 1:
        inventory = [str(p.relative_to(root)) for p in configs]
        mounts = [str(p.relative_to(root)) for p in root.glob('*')]
        raise RuntimeError(f'Expected one final adapter for {slug}, got {len(matches)}; '
                           f'mounts={mounts}; adapter_configs={inventory}')
    config = json.loads(matches[0].read_text(encoding='utf-8'))
    if config.get('base_model_name_or_path') != 'Qwen/Qwen3-4B-Instruct-2507':
        raise RuntimeError('Unexpected adapter base model: '+str(matches[0]))
    return matches[0].parent
