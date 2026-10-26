"""Conservative lexical call analysis from failing test frames, without patches.

Not a Java compiler or coverage measurement. Static receiver types may differ
from runtime types; inheritance and overload resolution remain incomplete.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
from training_kaggle.reproduce_defects4j import candidates


def is_test(path):
    return any(p.lower() in {'test', 'tests', 'junit', 'target', 'build'} for p in path.parts)


def enrich(work, trace):
    work = Path(work)
    existing = [c for c in candidates(work, trace) if not is_test(Path(c['file']))]
    seen = {(c['file'], c['method']) for c in existing}
    files, tests = {}, {}
    for path in work.rglob('*.java'):
        if is_test(path.relative_to(work)):
            tests.setdefault(path.name, []).append(path)
        else:
            files.setdefault(path.stem, []).append(path)
    for component, filename, line in re.findall(r'\bat ([\w.$]+)\(([^():]+\.java):(\d+)\)', trace):
        for test in tests.get(filename, []):
            lines = test.read_text(errors='replace').splitlines()
            failure_line = int(line)
            method = component.rsplit('.', 1)[-1]
            start = next((i for i in range(min(failure_line-1, len(lines)-1), -1, -1)
                          if re.search(r'\b'+re.escape(method)+r'\s*\(', lines[i])), None)
            if start is None:
                continue
            body = '\n'.join(lines[start:failure_line])
            # Drop comments and string contents so they do not create calls.
            body = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"', ' ', body, flags=re.S)
            types = {name: typ for typ, name in re.findall(r'\b([A-Z]\w*)\s+(\w+)\s*=', body)}
            imports = dict((name.rsplit('.',1)[-1], name) for name in
                           re.findall(r'^import\s+([\w.]+);', '\n'.join(lines), re.M))
            for receiver, called in reversed(re.findall(r'\b(\w+)\s*\.\s*(\w+)\s*\(', body)):
                typ = types.get(receiver) or (receiver if receiver in files and receiver[0].isupper() else None)
                if not typ:
                    continue
                for source in files.get(typ, []):
                    relative = source.relative_to(work).as_posix()
                    if typ in imports and not relative.endswith(imports[typ].replace('.', '/')+'.java'):
                        continue
                    text = source.read_text(errors='replace')
                    declaration = re.search(r'^\s*(?:public|protected|private)\s+[^;\n{}]*\b'+re.escape(called)+r'\s*\(', text, re.M)
                    if declaration is None or (relative, called) in seen:
                        continue
                    seen.add((relative, called))
                    number = text[:declaration.start()].count('\n')+1
                    source_lines = text.splitlines()
                    existing.append({'file': relative, 'method': called, 'line': number,
                        'rank': len(existing)+1, 'heuristic': 'lexical_call_before_failing_assertion',
                        'confidence': None, 'code_excerpt': '\n'.join(source_lines[max(0,number-2):number+28]),
                        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                        'test_evidence': {'file': test.relative_to(work).as_posix(),
                            'method': method, 'failure_line': failure_line,
                            'receiver': receiver, 'declared_type': typ}})
    return existing[:20]


def main(root):
    report = []
    for folder in sorted((Path(root)/'artifacts').iterdir()):
        if not (folder/'metadata.json').exists():
            continue
        meta = json.loads((folder/'metadata.json').read_text())
        if meta['reproduction_status'] != 'reproduced':
            continue
        path = folder/'candidates-enriched.json'
        if path.exists():
            report.append({'bug_id':folder.name, 'candidates':len(json.loads(path.read_text())), 'retained':True})
            continue
        result = enrich(folder/'worktree', (folder/'stack_trace.txt').read_text(errors='replace'))
        path.write_text(json.dumps(result, indent=2), encoding='utf-8')
        report.append({'bug_id':folder.name, 'candidates':len(result)})
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reproductions', required=True)
    main(parser.parse_args().reproductions)
