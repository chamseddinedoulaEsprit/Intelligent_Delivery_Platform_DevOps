"""Prepare the small existing-file diff. Never applies it."""
import argparse
import difflib
from pathlib import Path


def prepare(out):
    root = Path(__file__).resolve().parents[1]; changes = {}
    path = root / 'model_workflow/server.py'; before = path.read_text(encoding='utf-8')
    needle = 'from hybrid_analyzers.api_extension import HybridHandlerMixin, execute_hybrid_analysis'
    after = before.replace(needle, needle + '\nfrom pipeline_prototypes.application_extension import ROUTES as SEVEN_ROUTES, ASSET as SEVEN_ASSET, handle_post as seven_post, handle_asset as seven_asset, execute as execute_seven', 1)
    needle = "                if payload.get('_hybrid_analysis'):"
    after = after.replace(needle, "                if payload.get('_seven_prototype'):\n                    execute_seven(self,key,payload,cancel)\n                    continue\n" + needle, 1)
    needle = 'class Handler(AnalysisHandlerMixin, BaseHandler):\n    def do_POST(self):\n'
    after = after.replace(needle, needle + '        if urlsplit(self.path).path in SEVEN_ROUTES:\n            return seven_post(self)\n', 1)
    needle = '    def do_GET(self):\n        path=urlsplit(self.path).path\n'
    after = after.replace(needle, needle + '        if path==SEVEN_ASSET:\n            return seven_asset(self)\n', 1)
    if after == before or 'return seven_post(self)' not in after or 'execute_seven(self,key,payload,cancel)' not in after: raise ValueError('source_changed')
    changes[path] = before, after
    path = root / 'model_workflow/dashboard.html'; before = path.read_text(encoding='utf-8')
    needle = '<script src="/analysis/assets/hybrid-dashboard.js" defer></script>'
    if needle not in before: raise ValueError('dashboard_changed')
    after = before.replace(needle, needle + '\n<script src="/analysis/assets/seven-prototypes.js" defer></script>', 1)
    changes[path] = before, after
    diff = ''.join(''.join(difflib.unified_diff(a.splitlines(True), b.splitlines(True),
                 fromfile='a/' + p.relative_to(root).as_posix(), tofile='b/' + p.relative_to(root).as_posix())) for p, (a, b) in changes.items())
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    (out / 'integration-proposee.diff').write_text(diff, encoding='utf-8')
    return diff


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); print(prepare(p.parse_args().out))
