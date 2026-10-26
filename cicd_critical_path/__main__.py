import argparse
import json
from .service import analyze_critical_path

parser = argparse.ArgumentParser()
sub = parser.add_subparsers(dest='command', required=True)
analyze = sub.add_parser('analyze')
analyze.add_argument('--repo', required=True)
analyze.add_argument('--workflow', required=True)
analyze.add_argument('--runs', type=int, default=10)
analyze.add_argument('--out', default='artifacts/runs')
analyze.add_argument('--template-only', action='store_true')
args = parser.parse_args()
print(json.dumps(analyze_critical_path(args.repo, args.workflow, args.runs, out=args.out, use_llm=not args.template_only), ensure_ascii=False, indent=2))
