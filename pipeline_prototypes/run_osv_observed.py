"""Query actual declared dependencies of this repository; no installation."""
from pathlib import Path
import json
import time
from .common import save, sha
from .dependencies import scan


if __name__ == '__main__':
    source = Path('platform_lab/requirements.lock.txt')
    # Predeclared bounded direct-package audit; never called a complete lock scan.
    names = {'requests', 'Flask', 'redis', 'Jinja2'}
    lines = [line for line in source.read_text().splitlines() if line.split('==')[0] in names]
    tick = time.perf_counter()
    output = scan({'manifest_type': 'requirements.txt', 'manifest_text': '\n'.join(lines)})
    save('artifacts/seven-prototypes-20261013/osv-observed-result.json',
         {'source': str(source), 'source_sha256': sha(source), 'audited_declared_lines': lines,
          'duration_s': time.perf_counter() - tick, 'result': output,
          'limit': 'only four declared direct dependencies, graph and installed versions not verified'})
    print(json.dumps({'status': output['status'], 'findings': len(output['facts']['findings']),
                      'query_failures': output['facts']['query_failures']}))
