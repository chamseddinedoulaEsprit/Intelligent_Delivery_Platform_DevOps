"""JSON file -> consultative result; no model is pulled or selected implicitly."""
import argparse
import json
from pathlib import Path
from .service import analyze


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--analyzer', required=True, choices=['4.09', '3.06', '1.01', '1.04'])
    parser.add_argument('--input', required=True)
    parser.add_argument('--out', default='artifacts/runs')
    parser.add_argument('--rules-only', action='store_true')
    args = parser.parse_args()
    inputs = json.loads(Path(args.input).read_text(encoding='utf-8'))
    print(json.dumps(analyze(args.analyzer, inputs, use_llm=not args.rules_only, out=args.out), ensure_ascii=False, indent=2))
