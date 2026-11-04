"""Receipt diagnostics only; no collection, synchronization or model call."""
import hashlib
from delivery.models import encoded
from .models import CIImport

def collection_status(run):
    row=CIImport.objects.filter(pipeline=run).first()
    if row is None:
        return {'status':'RECEIPT_MISSING','access_refused':[],'missing':[],'other_errors':[]}
    if hashlib.sha256(encoded(row.receipt)).hexdigest()!=row.sha256:
        return {'status':'RECEIPT_INVALID','access_refused':[],'missing':[],'other_errors':[]}
    refused=[];missing=[];errors=[]
    for issue in row.receipt.get('issues',[]):
        item={k:issue[k] for k in ('resource','job_id','code') if k in issue}
        if issue.get('code') in ('http_401','http_403'):refused.append(item)
        elif issue.get('code') in ('report_absent_or_ambiguous','report_binding_unproven','http_404','http_410','empty_log'):missing.append(item)
        else:errors.append(item)
    return {'status':'COLLECTION_PARTIAL' if refused or missing or errors else 'COLLECTED_WITHIN_SCOPE',
        'remote_run_id':row.remote_run_id,'remote_attempt':row.remote_attempt,
        'receipt_sha256':row.sha256,'access_refused':refused,'missing':missing,'other_errors':errors,
        'stored_evidence':list(run.evidence.values('kind','sha256')),
        'analysis_execution':'explicit_authorization_required',
        'cause_confirmed':False}
