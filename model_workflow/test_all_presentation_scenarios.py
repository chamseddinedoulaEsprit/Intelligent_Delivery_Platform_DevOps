"""Exercise the 48 published demos through authenticated local API, sequentially."""
import argparse
import json
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from platform_lab.store import clean


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--resume')
    args = parser.parse_args()
    out = Path(args.resume) if args.resume else Path('artifacts/all-presentation-scenarios-20261013') / time.strftime('%Y%m%dT%H%M%S')
    out.mkdir(parents=True, exist_ok=True)
    token = next(a['token'] for a in json.loads(Path('lab/results/hardened-service/auth.json').read_text())['accounts'] if a['role'] in ('operator', 'admin'))

    last_request = [0.0]
    def call(path, body=None):
        headers = {'Authorization': 'Bearer ' + token}
        if body is not None:
            headers['Content-Type'] = 'application/json'
        request = Request('http://127.0.0.1:8005' + path, headers=headers, data=None if body is None else json.dumps(body).encode())
        for attempt in range(7):
            time.sleep(max(0, 1.2 - (time.monotonic() - last_request[0])))
            last_request[0] = time.monotonic()
            try:
                with urlopen(request, timeout=30) as response:
                    return response.status, json.load(response)
            except HTTPError as exc:
                value = json.load(exc)
                if exc.code != 429 or attempt == 6:
                    return exc.code, value
                time.sleep(10)

    code, catalog = call('/api/agents')
    assert code == 200 and len(catalog) == 16
    (out / 'catalog.json').write_text(json.dumps(clean(catalog), ensure_ascii=False, indent=2), encoding='utf-8')
    rows = json.loads((out / 'results.json').read_text(encoding='utf-8')) if args.resume else []
    # Fast facts first. Never invoke the Docker mutation suite.
    ordered = sorted(catalog, key=lambda row: (row['presentation_engine'] == 'profile', row['id']))
    for row in ordered:
        for scenario in row['scenarios']:
            previous = next((entry for entry in rows if entry['idea'] == row['id'] and entry['scenario'] == scenario['id']), None)
            if previous and previous['outcome'] in ('completed', 'failed', 'cancelled', 'submission_error'):
                continue
            start = time.monotonic()
            entry = {'idea': row['id'], 'scenario': scenario['id'], 'origin': scenario['provenance']}
            body = {'id': row['id'], 'data': scenario['input'], 'mode': 'personalized'} if row['presentation_engine'] == 'profile' else scenario['input']
            try:
                if previous and previous.get('job_id'):
                    code, queued = 202, {'job_id': previous['job_id']}
                    entry['resumed_existing_job'] = True
                else:
                    code, queued = call(row['presentation_endpoint'], body)
                entry['http_status'] = code
                if code != 202:
                    entry.update(outcome='submission_error', response=queued)
                else:
                    entry['job_id'] = queued['job_id']
                    deadline = time.monotonic() + 360
                    while time.monotonic() < deadline:
                        job_code, job = call('/api/jobs/' + queued['job_id'])
                        if job_code != 200:
                            raise RuntimeError('job_poll_http_' + str(job_code))
                        if job['state'] in ('completed', 'failed', 'cancelled'):
                            break
                        time.sleep(.5)
                    else:
                        entry.update(outcome='deadline_exceeded', job=job)
                        raise TimeoutError('Queued job has not finished; no further jobs submitted')
                    entry.update(outcome=job['state'], result=job.get('result'))
            except Exception as exc:
                entry.update(error_type=type(exc).__name__)
                if 'outcome' not in entry:
                    entry['outcome'] = 'transport_error'
            entry['elapsed_s'] = round(time.monotonic() - start, 3)
            if previous:
                (out / ('original-' + row['id'] + '-' + scenario['id'] + '.json')).write_text(json.dumps(previous, indent=2), encoding='utf-8')
                rows[rows.index(previous)] = clean(entry)
            else:
                rows.append(clean(entry))
            (out / 'results.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps({key: entry[key] for key in ('idea', 'scenario', 'outcome', 'elapsed_s')}, ensure_ascii=False), flush=True)
            if entry['outcome'] in ('deadline_exceeded', 'transport_error'):
                print('Stopped on unresolved transport/job. Remaining scenarios not executed.', flush=True)
                return
    print('Executed scenarios: ' + str(len(rows)) + '; artifacts: ' + str(out), flush=True)


if __name__ == '__main__':
    main()
