import argparse
import json
from .service import analyze_change_coverage

parser = argparse.ArgumentParser()
sub = parser.add_subparsers(dest='command', required=True)
analyze = sub.add_parser('analyze')
analyze.add_argument('--base', required=True)
analyze.add_argument('--head', required=True)
analyze.add_argument('--coverage', required=True)
analyze.add_argument('--repo', default='.')
analyze.add_argument('--out', default='artifacts/runs')
analyze.add_argument('--template-only', action='store_true')
args = parser.parse_args()
print(json.dumps(analyze_change_coverage(args.base, args.head, args.coverage, repo=args.repo, out=args.out, use_llm=not args.template_only), ensure_ascii=False, indent=2))
