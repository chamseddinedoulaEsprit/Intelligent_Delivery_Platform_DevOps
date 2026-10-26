"""Read-only boundary for a candidate multitask adapter.

Validation is structural only; a concordant explanation still needs human review.
This module neither executes actions nor replaces specialist computations.
"""
import json
from training_kaggle.build_tool_corpus import SYSTEM

FIELDS={'task','decision','evidence_ids','explanation','next_check','authorizes_execution'}


def messages(task, computed, evidence_id):
    if not isinstance(computed,dict) or not isinstance(computed.get('decision'),str):
        raise ValueError('An actual specialist result is required')
    if computed.get('authorizes_execution') is not False:
        raise ValueError('Specialist result must disable execution')
    if not isinstance(evidence_id,str) or not evidence_id:
        raise ValueError('Supplied evidence reference required')
    return [{'role':'system','content':SYSTEM}, {'role':'user','content':json.dumps({
        'task':task,'computed':computed,'evidence_id':evidence_id,
        'source':'provided_specialist_result'},ensure_ascii=False,separators=(',',':'))}]


def validate(raw, task, computed, evidence_id):
    errors=[]
    try:
        value=json.loads(raw)
    except (TypeError,ValueError):
        value=None;errors.append('invalid_json')
    if not isinstance(value,dict):
        errors.append('object_required')
    else:
        if set(value)!=FIELDS:errors.append('schema_fields')
        if value.get('task')!=task:errors.append('task_mismatch')
        if value.get('decision')!=computed['decision']:errors.append('decision_mismatch')
        if value.get('evidence_ids')!=[evidence_id]:errors.append('reference_mismatch')
        for field in ('explanation','next_check'):
            if not isinstance(value.get(field),str) or not value[field].strip():errors.append(field+'_required')
        if value.get('authorizes_execution') is not False:errors.append('execution_forbidden')
    return {'status':'invalid' if errors else 'review_required','raw_response':raw,
            'parsed_response':value,'errors':errors,'computed':computed,
            'authorizes_execution':False,'semantic_review':'pending'}
