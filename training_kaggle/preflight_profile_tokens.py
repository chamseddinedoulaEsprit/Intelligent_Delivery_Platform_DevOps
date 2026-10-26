"""Measure exact Qwen conversation lengths; downloads tokenizer only, never weights."""
import argparse
import hashlib
import json
from pathlib import Path
import requests
from training_kaggle.profile_campaign import MODEL, REVISION
from training_kaggle.train_qlora import encode


def preflight(data, out, tokenizer_dir):
    data, out, tokenizer_dir = Path(data), Path(out), Path(tokenizer_dir)
    if out.exists():
        raise FileExistsError('Preserve previous token reports')
    tokenizer_dir.mkdir(parents=True, exist_ok=True)
    files = ('config.json', 'tokenizer_config.json', 'tokenizer.json')
    for name in files:
        target = tokenizer_dir / name
        if target.exists():
            continue
        url = f'https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}'
        with requests.get(url, timeout=120, stream=True) as response:
            response.raise_for_status()
            blob = bytearray()
            for chunk in response.iter_content(65536):
                blob.extend(chunk)
                if len(blob) > 32_000_000:
                    raise ValueError('Tokenizer artifact exceeded 32 MB')
        target.write_bytes(blob)
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(str(tokenizer_dir), local_files_only=True)
    cfg = json.loads((data / 'config.json').read_text(encoding='utf-8')) if (data / 'config.json').exists() else {
        'max_length': 2048, 'max_new_tokens': 512}
    rows = []
    for split in ('train', 'validation', 'test'):
        for line in (data / (split + '.jsonl')).read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            encoded = encode(row, tokenizer, cfg['max_length'])
            prompt = tokenizer.apply_chat_template(row['messages'][:-1], tokenize=True, add_generation_prompt=True)
            if isinstance(prompt, dict) or hasattr(prompt, 'keys'):
                prompt = prompt['input_ids']
            rows.append({'sample_id': row['sample_id'], 'split': split, 'prompt_tokens': len(prompt),
                         'conversation_tokens': len(encoded['input_ids']),
                         'within_generation_budget': len(prompt) + cfg['max_new_tokens'] <= cfg['max_length']})
    report = {'model': MODEL, 'revision': REVISION, 'model_loaded': False,
              'tokenizer_sha256': {n: hashlib.sha256((tokenizer_dir / n).read_bytes()).hexdigest() for n in files},
              'data_sha256': {s: hashlib.sha256((data / (s + '.jsonl')).read_bytes()).hexdigest()
                              for s in ('train', 'validation', 'test')},
              'rows': rows, 'max_prompt_tokens': max(r['prompt_tokens'] for r in rows),
              'passed': all(r['within_generation_budget'] for r in rows)}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', required=True); parser.add_argument('--out', required=True)
    parser.add_argument('--tokenizer-dir', required=True)
    args = parser.parse_args()
    report = preflight(args.data, args.out, args.tokenizer_dir)
    print(json.dumps({'passed': report['passed'], 'rows': len(report['rows']),
                      'max_prompt_tokens': report['max_prompt_tokens'], 'model_loaded': False}))
    if not report['passed']:
        raise SystemExit(1)
