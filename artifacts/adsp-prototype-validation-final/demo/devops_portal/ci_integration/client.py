"""Public GitHub Actions GET-only client, closed paths and bounded downloads."""
import hashlib
import io
import json
import math
import re
import time
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit

class CIError(ValueError):
    """Static diagnostic only; never carry response bodies or signed URLs."""

def require(condition,code='invalid_ci_response'):
    if not condition: raise CIError(code)

def repository_name(value):
    require(isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}',value)
            and '..' not in value,'invalid_repository_name')
    return value.lower()

def positive(value):
    require(type(value) is int and 0<value<2**63,'invalid_remote_id')
    return value

def stamp(value):
    try:
        d=datetime.fromisoformat(value.replace('Z','+00:00'))
        require(d.tzinfo is not None and d<=datetime.now(timezone.utc),'invalid_ci_time')
        return d
    except (ValueError,TypeError,AttributeError):
        raise CIError('invalid_ci_time') from None

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

class GitHub:
    def __init__(self,name,*,token=''):
        self.name=repository_name(name)
        require(isinstance(token,str) and len(token)<=1024 and not any(ord(c)<33 or ord(c)>126 for c in token),'invalid_ci_credential')
        self._token=token
        self.sensitive_values=(token,) if token else ()
        self.prefix='/repos/'+self.name
        self.opener=build_opener(ProxyHandler({}),NoRedirect())
        self.deadline=time.monotonic()+90
        self.calls=0
        self.trace=[]

    def _read(self,url,limit,*,redirect=False):
        require(time.monotonic()<self.deadline and self.calls<32,'collection_budget')
        self.calls+=1
        try:
            headers={
                'User-Agent':'IDP-public-read-only-prototype',
                'Accept':'application/vnd.github+json',
                'X-GitHub-Api-Version':'2022-11-28'}
            if self._token and urlsplit(url).hostname=='api.github.com':
                headers['Authorization']='Bearer '+self._token
            request=Request(url,method='GET',headers=headers)
            with self.opener.open(request,timeout=min(8,max(.1,self.deadline-time.monotonic()))) as response:
                require(response.status==200,'unexpected_http_status')
                chunks=[];size=0
                while True:
                    require(time.monotonic()<self.deadline,'collection_timeout')
                    block=response.read(min(16384,limit+1-size))
                    if not block: break
                    chunks.append(block);size+=len(block)
                    require(size<=limit,'response_size_limit')
                data=b''.join(chunks)
                return data
        except HTTPError as exc:
            if redirect and exc.code in (301,302,303,307,308):
                target=exc.headers.get('Location','');parts=urlsplit(target)
                require(parts.scheme=='https' and not parts.username and not parts.password and
                    parts.port in (None,443) and not parts.fragment and
                    re.fullmatch(r'(?:productionresultssa[a-z0-9]*\.blob\.core\.windows\.net|[a-z0-9-]+\.actions\.githubusercontent\.com)',parts.hostname or ''),
                    'download_redirect_refused')
                return self._read(target,limit,redirect=False)
            raise CIError('http_'+str(exc.code)) from None
        except (URLError,TimeoutError,OSError):
            raise CIError('ci_unavailable') from None

    def get(self,suffix,*,binary=False):
        allowed=(
            r'',r'/actions/workflows\?per_page=30&page=[12]',
            r'/actions/runs\?per_page=30&page=[12]',
            r'/actions/runs/[1-9][0-9]*/attempts/[1-9][0-9]*',
            r'/actions/runs/[1-9][0-9]*/attempts/[1-9][0-9]*/jobs\?per_page=30&page=[123]',
            r'/actions/runs/[1-9][0-9]*/artifacts\?per_page=30&page=[12]',
            r'/actions/jobs/[1-9][0-9]*/logs',
            r'/actions/artifacts/[1-9][0-9]*/zip')
        require(isinstance(suffix,str) and any(re.fullmatch(p,suffix) for p in allowed),'endpoint_refused')
        is_download=suffix.endswith(('/logs','/zip'))
        require(binary==is_download,'invalid_download_request')
        limit=131072 if suffix.endswith('/logs') else 1048576  # Real failed-job logs often exceed 64 KiB.
        data=self._read('https://api.github.com'+self.prefix+suffix,limit,redirect=is_download)
        self.trace.append({'path':self.prefix+suffix,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
        if binary: return data
        try: result=json.loads(data)
        except (ValueError,UnicodeError): raise CIError('invalid_json') from None
        require(isinstance(result,dict),'invalid_json')
        return result

    def listing(self,suffix,key,maximum=60):
        records=[];total=None
        for page in range(1,4):
            data=self.get(suffix+f'?per_page=30&page={page}')
            count=data.get('total_count')
            require(type(count) is int and 0<=count<=maximum,'pagination_limit')
            require(total is None or total==count,'pagination_changed')
            total=count;batch=data.get(key)
            require(isinstance(batch,list) and len(batch)<=30 and all(isinstance(x,dict) for x in batch))
            records.extend(batch)
            require(len({positive(x.get('id')) for x in records})==len(records),'duplicate_remote_id')
            require(len(records)<=total,'pagination_changed')
            if len(records)==total: return records
            require(len(batch)==30,'partial_response')
        raise CIError('pagination_limit')

    def catalog(self):
        # Discovery is intentionally a window, not an assertion of completeness.
        result={}
        for suffix,key in [('/actions/workflows','workflows'),('/actions/runs','workflow_runs')]:
            data=self.get(suffix+'?per_page=30&page=1')
            require(isinstance(data.get(key),list) and len(data[key])<=30)
            result[key]=[{k:r.get(k) for k in ('id','name','status','conclusion','head_sha','run_attempt')} for r in data[key]]
            result[key+'_total']=data.get('total_count')
        return result

    def collect(self,run_id,attempt):
        try:
            return self._collect(run_id,attempt)
        except CIError: raise
        except (KeyError,ValueError,TypeError,AttributeError,OverflowError):
            raise CIError('invalid_ci_response') from None

    def _collect(self,run_id,attempt):
        positive(run_id);positive(attempt)
        repo=self.get('')
        require(repo.get('private') is False and repository_name(repo.get('full_name'))==self.name,'repository_mismatch')
        positive(repo.get('id'))
        run=self.get(f'/actions/runs/{run_id}/attempts/{attempt}')
        require(run.get('id')==run_id and run.get('run_attempt')==attempt,'attempt_mismatch')
        require(run.get('repository',{}).get('id')==repo['id'],'repository_mismatch')
        require(run.get('status')=='completed','only_completed_attempts')
        require(run.get('conclusion') in ('success','failure','cancelled','timed_out','neutral','skipped','action_required','startup_failure','stale'),'unknown_conclusion')
        require(isinstance(run.get('head_sha'),str) and re.fullmatch('[0-9a-f]{40}',run['head_sha']),'invalid_commit')
        positive(run.get('workflow_id'));started=stamp(run.get('run_started_at'))
        jobs=self.listing(f'/actions/runs/{run_id}/attempts/{attempt}/jobs','jobs',maximum=20)
        require(jobs,'jobs_missing')
        issues=[];logs={};reports={}
        for job in jobs:
            require(job.get('run_id')==run_id and job.get('run_attempt')==attempt and job.get('head_sha')==run['head_sha'],'job_scope_mismatch')
            require(job.get('status')=='completed' and job.get('conclusion') in ('success','failure','cancelled','timed_out','neutral','skipped','action_required','startup_failure','stale'),'job_not_terminal')
            require(isinstance(job.get('name'),str) and 0<len(job['name'])<=240)
            begin=stamp(job['started_at']) if job.get('started_at') else None
            end=stamp(job['completed_at']) if job.get('completed_at') else None
            require(not begin or begin>=started,'job_time_mismatch')
            # A skipped job never ran: GitHub may report it "starting" a second after it ended.
            # It is imported with a zero duration; a job that ran must stay ordered.
            require(job['conclusion'] in ('skipped','neutral') or not (begin and end) or begin<=end,'job_time_mismatch')
            try:
                data=self.get(f"/actions/jobs/{positive(job['id'])}/logs",binary=True)
                text=data.decode('utf-8')
                require(text.strip(),'empty_log')
                logs[str(job['id'])]=text
            except (CIError,UnicodeError) as exc:
                issues.append({'resource':'log','job_id':job['id'],'code':str(exc) if isinstance(exc,CIError) else 'log_encoding'})
        ends=[stamp(j['completed_at']) for j in jobs if j.get('completed_at')]
        require(ends and max(ends)>=started,'completion_time_missing')
        try:
            artifacts=self.listing(f'/actions/runs/{run_id}/artifacts','artifacts')
            # A workflow cannot know the numeric job id, so it may name the report with the textual
            # job key. Such a report is accepted ONLY when its binding file proves run, attempt, SHA
            # and a unique job with that name; the name alone is never enough.
            names=[j['name'] for j in jobs];bound={};unproven=set();ambiguous=set()
            textual=[a for a in artifacts if isinstance(a.get('name'),str) and TEXTUAL_REPORT.fullmatch(a['name'])]
            grouped={}
            for a in textual:
                grouped.setdefault(TEXTUAL_REPORT.fullmatch(a['name']).group(1), []).append(a)
            for key, candidates in grouped.items():
                if names.count(key)!=1:
                    if names.count(key):
                        unproven.add(key)
                    continue
                if len(candidates)>1:
                    ambiguous.add(key);continue
                a=candidates[0]
                scope=a.get('workflow_run',{})
                if a.get('expired') is not False or scope.get('id')!=run_id or scope.get('head_sha')!=run['head_sha']:
                    unproven.add(key);continue
                data=self.get(f"/actions/artifacts/{positive(a['id'])}/zip",binary=True)
                b=junit_binding(data)
                if not (b and b['run_id']==run_id and b['run_attempt']==attempt and b['head_sha']==run['head_sha']
                        and b['job']==key and names.count(key)==1):
                    unproven.add(key);continue
                bound[str(next(j for j in jobs if j['name']==key)['id'])]=junit(data)
            for job in jobs:
                matches=[a for a in artifacts if a.get('name')==f"junit-job-{job['id']}"]
                if str(job['id']) in bound:
                    if matches:  # Two candidate reports for one job: refuse rather than choose.
                        issues.append({'resource':'tests','job_id':job['id'],'code':'report_absent_or_ambiguous'});continue
                    reports[str(job['id'])]=bound[str(job['id'])];continue
                if job['name'] in ambiguous:
                    issues.append({'resource':'tests','job_id':job['id'],'code':'report_absent_or_ambiguous'});continue
                if len(matches)!=1 or matches[0].get('expired') is not False:
                    code='report_binding_unproven' if job['name'] in unproven and not matches else 'report_absent_or_ambiguous'
                    issues.append({'resource':'tests','job_id':job['id'],'code':code});continue
                a=matches[0]
                if a.get('workflow_run',{}).get('id')!=run_id or a.get('workflow_run',{}).get('head_sha')!=run['head_sha']:
                    raise CIError('report_scope_mismatch')
                reports[str(job['id'])]=junit(self.get(f"/actions/artifacts/{positive(a['id'])}/zip",binary=True))
        except CIError as exc:
            issues.append({'resource':'tests','code':str(exc)})
        return {'repository_id':repo['id'],'repository':self.name,'run_id':run_id,'attempt':attempt,
            'workflow_id':run['workflow_id'],'commit_sha':run['head_sha'],'conclusion':run['conclusion'],
            'workflow_path':run.get('path') if isinstance(run.get('path'),str)
                and re.fullmatch(r'\.github/workflows/[A-Za-z0-9_.-]{1,100}\.ya?ml',run['path']) else None,
            'started_at':started.isoformat(),'finished_at':max(ends).isoformat(),
            'jobs':jobs,'logs':logs,'reports':reports,'issues':issues,'trace':self.trace}

BINDING='idp-binding.json'
NUMERIC_REPORT=re.compile(r'junit-job-[1-9][0-9]*')
TEXTUAL_REPORT=re.compile(r'junit-job-([A-Za-z_][A-Za-z0-9_.-]{0,99})')

def junit_binding(data):
    """Read the workflow-written binding {run_id, run_attempt, head_sha, job}; None if absent or invalid."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries=[e for e in archive.infolist() if e.filename==BINDING]
            if len(entries)!=1 or entries[0].file_size>4096 or entries[0].flag_bits & 1:return None
            value=json.loads(archive.read(entries[0]).decode('utf-8'))
    except (ValueError,UnicodeError,zipfile.BadZipFile,RuntimeError,NotImplementedError):
        return None
    keys={'run_id','run_attempt','head_sha','job'}
    if not isinstance(value,dict) or set(value)!=keys:return None
    if type(value['run_id']) is not int or type(value['run_attempt']) is not int:return None
    if not isinstance(value['head_sha'],str) or not isinstance(value['job'],str):return None
    return value

def junit(data):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries=archive.infolist()
            require(0<len(entries)<=10,'archive_limit')
            require(sum(x.file_size for x in entries)<=1048576,'archive_limit')
            cases=[]
            for entry in entries:
                require(not entry.filename.startswith(('/','\\')) and ':' not in entry.filename
                        and '..' not in entry.filename.replace('\\','/').split('/'),'archive_path')
                require(not entry.flag_bits & 1 and entry.file_size<=524288,'archive_limit')
                if entry.filename==BINDING:continue  # Provenance file, read by junit_binding().
                require(entry.filename.endswith('.xml') and not entry.is_dir(),'archive_format')
                xml=archive.read(entry)
                require(b'<!DOCTYPE' not in xml.upper() and b'<!ENTITY' not in xml.upper() and b'\x00' not in xml,'xml_entities')
                root=ET.fromstring(xml)
                require(root.tag in ('testsuite','testsuites'),'xml_format')
                for case in root.iter('testcase'):
                    name=case.get('name','')
                    require(0<len(name)<=240,'test_name')
                    duration=float(case.get('time')) if case.get('time') is not None else None
                    require(duration is None or (math.isfinite(duration) and duration>=0),'test_duration')
                    outcome='error' if case.find('error') is not None else 'fail' if case.find('failure') is not None else 'skipped' if case.find('skipped') is not None else 'pass'
                    cases.append({'name':name,'outcome':outcome,'duration_s':duration})
                    require(len(cases)<=1000,'test_limit')
            require(cases,'empty_test_report')
            return cases
    except CIError: raise
    except (ValueError,zipfile.BadZipFile,ET.ParseError,RuntimeError,NotImplementedError):
        raise CIError('invalid_test_report') from None
