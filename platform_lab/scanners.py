"""Adapters for actual scanner formats and a scoped native Compose scanner."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from .store import utc,clean

def trivy_report(value,*,artifact,available_at,database_as_of,execution_succeeded=False):
    if value.get('SchemaVersion')!=2 or not isinstance(value.get('Results'),list):raise ValueError('Expected Trivy schema 2 JSON Results')
    findings=[]
    for target in value['Results']:
        for finding in target.get('Vulnerabilities',[]) or []:
            row={'id':finding['VulnerabilityID'],'severity':finding.get('Severity','UNKNOWN'),
                 'package':finding['PkgName'],'source_ref':target.get('Target','unknown')}
            if finding.get('InstalledVersion'):row['installed_version']=finding['InstalledVersion']
            if finding.get('FixedVersion'):row['fixed_version']=finding['FixedVersion']
            findings.append(row)
    return {'complete':execution_succeeded is True and value.get('Metadata',{}).get('ImageConfig') is not None,
        'scanner':'trivy','version':str(value.get('Trivy',{}).get('Version','unknown')),
        'artifact':artifact,'available_at':available_at,'database_as_of':database_as_of,'findings':findings}

def checkov_report(value):
    if isinstance(value,list):reports=value
    elif isinstance(value,dict):reports=[value]
    else:raise ValueError('Expected Checkov JSON report')
    findings=[]
    for report in reports:
        result=report.get('results')
        if not isinstance(result,dict):raise ValueError('Missing Checkov results')
        for f in result.get('failed_checks',[]):
            findings.append({'scanner_rule':f['check_id'],'resource':f.get('resource','unknown'),
                'file':f.get('file_path'),'lines':f.get('file_line_range'),'name':f.get('check_name')})
    return {'findings':findings,'complete':all(not r.get('results',{}).get('parsing_errors') for r in reports),
            'scope':'Imported Checkov results, not normalized local rules','available_at':utc()}

def compose_scan(value):
    if not isinstance(value,dict) or not isinstance(value.get('services'),dict):raise ValueError('Expected Docker Compose JSON services')
    findings=[];unknown=[]
    for name,service in value['services'].items():
        if not isinstance(service,dict):raise ValueError('Compose service must be an object')
        for field,bad,rule in [('privileged',True,'privileged_container'),('network_mode','host','host_network'),('pid','host','host_pid')]:
            if service.get(field)==bad:findings.append({'resource':name,'rule':rule})
        if service.get('user') in (None,'0','root','0:0'):findings.append({'resource':name,'rule':'nonroot_user_not_demonstrated'})
        if service.get('read_only') is not True:findings.append({'resource':name,'rule':'writable_root_filesystem'})
        for port in service.get('ports',[]):
            host=port.get('host_ip') if isinstance(port,dict) else str(port).split(':')[0] if str(port).count(':')>=2 else None
            if host not in ('127.0.0.1','::1'):findings.append({'resource':name,'rule':'non_loopback_or_unspecified_publication'})
        for key,val in (service.get('environment') or {}).items():
            if any(part in key.lower() for part in ('password','secret','token')) and val and '${' not in str(val):
                findings.append({'resource':name,'rule':'inline_secret_value','field':key}) # Value never disclosed.
        if 'image' not in service:unknown.append(name+':image')
    return {'scanner':'idp-compose-scoped','version':'1','available_at':utc(),'findings':findings,
            'unknown':unknown,'complete_for_declared_rules':not unknown,
            'limits':['Scoped JSON Compose checks; does not implement full Checkov, vulnerability scanning or runtime hardening.']}

def vulnerability_scan(image,output):
    """Offline only. Missing scanner/DB is recorded, never reported clean."""
    path=Path(output);path.parent.mkdir(parents=True,exist_ok=True)
    executable=shutil.which('trivy')
    if not executable:
        result={'status':'blocked','reason':'Trivy executable not installed; no vulnerability scan executed','image':image,'available_at':utc()}
    else:
        command=[executable,'image','--offline-scan','--skip-db-update','--skip-java-db-update','--format','json',image]
        try:
            run=subprocess.run(command,capture_output=True,text=True,timeout=90)
            result={'status':'executed' if run.returncode==0 else 'blocked','command':command,'returncode':run.returncode,
                    'stdout':run.stdout,'stderr':run.stderr,'available_at':utc()}
        except subprocess.TimeoutExpired:result={'status':'blocked','reason':'Scanner deadline exceeded','available_at':utc()}
    path.write_text(json.dumps(clean(result),indent=2),encoding='utf-8');return result
