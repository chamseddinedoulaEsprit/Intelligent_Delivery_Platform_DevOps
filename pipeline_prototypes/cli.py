import argparse
import json
from pathlib import Path
from .service import analyze, ENDPOINTS

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--idea', choices=sorted(ENDPOINTS.values()), required=True)
    parser.add_argument('--input', required=True); parser.add_argument('--out', default='artifacts/runs')
    args = parser.parse_args()
    print(json.dumps(analyze(args.idea, json.loads(Path(args.input).read_text(encoding='utf-8')), out=args.out), ensure_ascii=False, indent=2))
