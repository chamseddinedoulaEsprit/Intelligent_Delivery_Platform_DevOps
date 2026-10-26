"""Prepare minimal reviewable patches; never edits application files."""
import difflib
import hashlib
from pathlib import Path


def prepare(out):
    root = Path(__file__).resolve().parents[1]
    changes = {}
    path = root / 'platform_lab/api.py'
    before = path.read_text(encoding='utf-8')
    after = before.replace('ROOT=Path(__file__)',
        'from hybrid_analyzers.api_extension import HybridRuntimeMixin, HybridHandlerMixin, execute_hybrid_analysis\n\nROOT=Path(__file__)', 1)
    after = after.replace('class Runtime:', 'class Runtime(HybridRuntimeMixin):', 1)
    after = after.replace('class Handler(BaseHTTPRequestHandler):', 'class Handler(HybridHandlerMixin,BaseHTTPRequestHandler):', 1)
    needle = "                ids=list(SPECS) if payload.get('suite') else [payload['id']]"
    replacement = """                if '_hybrid_analysis' in payload:
                    execute_hybrid_analysis(self,key,payload,lambda:self.store.job(key)['cancel_requested'])
                    continue
""" + needle
    if needle not in after or after == before:
        raise ValueError('integration_source_changed')
    after = after.replace(needle, replacement, 1)
    after = after.replace("script-src 'unsafe-inline'", "script-src 'self' 'unsafe-inline'", 1)
    changes[path] = (before, after)
    path = root / 'platform_lab/dashboard.html'
    before = path.read_text(encoding='utf-8')
    after = before.replace('</script></html>', '</script><script src="/analysis/assets/hybrid-dashboard.js" defer></script></html>', 1)
    if before == after:
        raise ValueError('dashboard_source_changed')
    changes[path] = before, after
    target = Path(out)
    target.mkdir(parents=True, exist_ok=True)
    diff = ''.join(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                              fromfile='a/' + str(path.relative_to(root)).replace('\\', '/'),
                                              tofile='b/' + str(path.relative_to(root)).replace('\\', '/')))
                   for path, (before, after) in changes.items())
    (target / 'integration-proposee.diff').write_text(diff, encoding='utf-8')
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() for path in changes}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    print(prepare(parser.parse_args().out))
