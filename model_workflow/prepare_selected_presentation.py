"""Prepare a reviewable integration diff without changing existing files."""
import difflib
import hashlib
import json
from pathlib import Path
from model_workflow.selected_portfolio import SELECTED, scenarios


def main():
    output = Path('artifacts/selected-presentation-20261013')
    output.mkdir(parents=True, exist_ok=True)
    replacements = {
        'model_workflow/server.py': [
            ('class Runtime(AnalysisRuntimeMixin, BaseRuntime):', "from .selected_portfolio import attach_catalog\nfrom .selected_presentation_extension import ASSET as SELECTED_ASSET, serve_script\n\nclass Runtime(AnalysisRuntimeMixin, BaseRuntime):"),
            ('        return rows\n', '        return attach_catalog(rows)\n'),
            ('        if path==SEVEN_ASSET:', '        if path==SELECTED_ASSET:\n            return serve_script(self)\n        if path==SEVEN_ASSET:'),
            ("raw=(ROOT/'model_workflow/dashboard.html').read_bytes()", "raw=(ROOT/'model_workflow/selected_dashboard.html').read_bytes()"),
        ],
        'tests_hybrid/test_presentation_integration.py': [
            ("self.assertIn(b'/analysis/assets/hybrid-dashboard.js', handler.wfile.getvalue())", "self.assertIn(b'/analysis/assets/selected-dashboard.js', handler.wfile.getvalue())"),
        ],
    }
    diff = []
    hashes = {}
    for name, changes in replacements.items():
        path = Path(name)
        before = path.read_text(encoding='utf-8')
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        after = before
        for old, new in changes:
            assert after.count(old) == 1, (name, old)
            after = after.replace(old, new)
        diff.extend(difflib.unified_diff(before.splitlines(True), after.splitlines(True), fromfile='a/' + name, tofile='b/' + name))
    (output / 'integration-proposee.diff').write_text(''.join(diff), encoding='utf-8')
    (output / 'scenarios.json').write_text(json.dumps({i: scenarios(i) for i in SELECTED}, ensure_ascii=False, indent=2), encoding='utf-8')
    (output / 'fichiers-existants-avant.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')
    print(''.join(diff))
    print('Prepared 16 ideas / 48 scenarios. Existing files unchanged.')


if __name__ == '__main__':
    main()
