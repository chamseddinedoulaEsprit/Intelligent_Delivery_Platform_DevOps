"""Bounded Linux/WSL reproduction with captured evidence and honest statuses."""
import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
import time
from collections import Counter
from pathlib import Path


def run(command, folder, name, seconds, env):
    start = time.time()
    with (folder/(name+'.stdout.txt')).open('w') as stdout, (folder/(name+'.stderr.txt')).open('w') as stderr:
        process = subprocess.Popen(command, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
        timed_out = False
        try:
            code = process.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            code = process.returncode
    result = {'command': command, 'exit_code': code, 'timeout': timed_out,
              'elapsed_seconds': round(time.time()-start, 2)}
    (folder/(name+'.json')).write_text(json.dumps(result, indent=2))
    return result


def candidates(work, trace):
    # Read only stack frames and buggy source tree, never patch/reference files.
    result, seen = [], set()
    for index, (component, filename, line) in enumerate(re.findall(r'\bat ([\w.$]+)\(([^():]+\.java):(\d+)\)', trace)):
        if component.startswith(('java.', 'javax.', 'sun.', 'org.junit.', 'junit.', 'org.apache.tools.ant.')):
            continue
        clazz, method = component.rsplit('.', 1)
        suffix = clazz.split('$')[0].replace('.', '/')+'.java'
        for path in work.rglob(filename):
            relative = path.relative_to(work).as_posix()
            if not relative.endswith(suffix) or '/test/' in '/'+relative or '/tests/' in '/'+relative:
                continue
            key = (relative, method)
            if key in seen:
                continue
            seen.add(key)
            lines = path.read_text(errors='replace').splitlines()
            number = int(line)
            excerpt = '\n'.join(lines[max(0, number-16):number+15])
            result.append({'file': relative, 'method': method, 'line': number,
                'rank': len(result)+1, 'heuristic': 'stack_frame_order',
                'confidence': None, 'code_excerpt': excerpt,
                'source_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        if len(result) >= 10:
            break
    return result


def reproduce(review, out, defects4j, java_home, limit=None):
    if os.name != 'posix':
        raise RuntimeError('Run inside WSL/Linux')
    root = Path(out).resolve()
    root.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, JAVA_HOME=str(Path(java_home).resolve()), TZ='America/Los_Angeles')
    env['PATH'] = env['JAVA_HOME']+'/bin:'+env['PATH']
    version = subprocess.run([env['JAVA_HOME']+'/bin/java', '-version'], capture_output=True, text=True)
    if 'version "11.' not in version.stderr:
        raise ValueError('Isolated JDK 11 required')
    rows = [json.loads(s) for s in Path(review).read_text().splitlines() if s.strip()]
    selected = rows[:limit] if limit else rows
    results = []
    for row in selected:
        project, bug = row['repository_id'], row['upstream_record']['bug.id']
        folder = root/'artifacts'/(project+'-'+bug)
        if (folder/'metadata.json').exists():
            results.append(json.loads((folder/'metadata.json').read_text()))
            continue
        if folder.exists():
            # Preserve an interrupted attempt before retrying; never delete it.
            archive = root/'interrupted'/(folder.name+'-'+str(time.time_ns()))
            archive.parent.mkdir(parents=True, exist_ok=True)
            if not folder.resolve().is_relative_to(root) or not archive.resolve().is_relative_to(root):
                raise ValueError('Attempt archive outside campaign')
            folder.rename(archive)
        folder.mkdir(parents=True)
        work = folder/'worktree'
        status = 'not_reproduced'
        checkout = run([defects4j, 'checkout', '-p', project, '-v', bug+'b', '-w', str(work)], folder, 'checkout', 600, env)
        if checkout['timeout']:
            status = 'timeout'
        elif checkout['exit_code'] != 0:
            status = 'not_reproduced'
        else:
            compile_result = run([defects4j, 'compile', '-w', str(work)], folder, 'compile', 600, env)
            status = 'timeout' if compile_result['timeout'] else 'build_failed'
            if compile_result['exit_code'] == 0 and not compile_result['timeout']:
                test = run([defects4j, 'test', '-r', '-w', str(work)], folder, 'test', 300, env)
                trace_path = work/'failing_tests'
                trace = trace_path.read_text(errors='replace') if trace_path.exists() else ''
                (folder/'stack_trace.txt').write_text(trace)
                observed = set(re.findall(r'^--- (.+)$', trace, re.M))
                expected = set(row['input']['context']['failing_tests'])
                # A build/test infrastructure crash is never counted as a reproduced bug.
                status = ('timeout' if test['timeout'] else
                          'test_failed_differently' if test['exit_code'] != 0 else
                          'reproduced' if expected and expected <= observed else
                          'partial_reproduction' if expected & observed else 'not_reproduced')
                (folder/'candidates.json').write_text(json.dumps(candidates(work, trace), indent=2))
        hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file()}
        metadata = {'bug_id': project+'-'+bug, 'project': project, 'split': row['split'],
            'reproduction_status': status, 'version': 'buggy',
            'source_revision': row['source_revision'], 'java': version.stderr,
            'timezone': env['TZ'], 'annotation_status': 'pending',
            'note': 'Matching failing test identifiers does not establish identical exception or causal explanation'}
        (folder/'sha256.json').write_text(json.dumps(hashes, indent=2))
        (folder/'metadata.json').write_text(json.dumps(metadata, indent=2))
        results.append(metadata)
        (root/'reproduction_manifest.json').write_text(json.dumps({'total_candidates': len(rows),
            'attempted': len(results), 'statuses': dict(Counter(r['reproduction_status'] for r in results)),
            'approved_rows': 0, 'training_executed': False}, indent=2))
        (root/'reproduction_packets.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in results))
        (root/'failures.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in results if r['reproduction_status'] != 'reproduced'))
        print(project+'-'+bug+': '+status, flush=True)
    (root/'reproduction_manifest.json').write_text(json.dumps({'total_candidates': len(rows),
        'attempted': len(results), 'complete': len(results)==len(selected),
        'statuses': dict(Counter(r['reproduction_status'] for r in results)),
        'approved_rows': 0, 'training_executed': False}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--defects4j', required=True)
    parser.add_argument('--java-home', required=True)
    parser.add_argument('--limit', type=int)
    args = parser.parse_args()
    reproduce(args.review, args.out, args.defects4j, args.java_home, args.limit)
