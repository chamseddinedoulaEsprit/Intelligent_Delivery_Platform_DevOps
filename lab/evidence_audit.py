"""Read historical traces without changing their code, reports or classifications."""
import json
from collections import Counter
from .common import LAB, RESULTS, read, save, sha
from .agent import text
from .llm import validate_final

OLD = LAB/'results'/'llm-20261002'/'comparison'


def audit():
    references = read(OLD/'controller'/'observed-references.json')
    rows = []; aggregate = {}
    for index, model in enumerate(('qwen2.5:3b', 'llama3.1:8b')):
        counts = Counter()
        for case in references:
            path = OLD/'diagnostics'/str(index)/case['run_id']/'llm.json'
            r = read(path); supplied = {'initial.json': [text(read(OLD/'views'/case['run_id']/'initial.json')), json.dumps(read(OLD/'views'/case['run_id']/'initial.json'), ensure_ascii=False)]}
            returned = set()
            for t in r['tool_trace']:
                if t['status'] != 'passed': continue
                supplied.setdefault(t['evidence_ref'], []).extend([json.dumps(t['result'], ensure_ascii=False), text(t['result'])])
                returned.update(x['id'] for x in t['result'].get('output', {}).get('matches', []))
            final, errors, invalid = validate_final(r.get('raw_final_response'), supplied, returned)
            issues = []
            if final is None: issues.append('invalid_or_truncated_json')
            elif errors: issues.append('schema_or_abstention_failure')
            for obs in (final or {}).get('observations', []):
                ref, quote = obs.get('evidence_ref'), obs.get('quote', '')
                if ref not in supplied:
                    issues.append('incident_id_used_as_source_id' if ref in returned else 'unprovided_or_invented_source')
                elif not any(quote in b for b in supplied[ref]):
                    other = [name for name, bodies in supplied.items() if name != ref and any(quote in b for b in bodies)]
                    issues.append('consulted_evidence_misattributed' if other else 'unsupported_or_self_generated_quote')
            for hyp in (final or {}).get('hypotheses', []):
                for ref in hyp.get('evidence_refs', []):
                    if ref not in supplied: issues.append('incident_id_used_as_source_id' if ref in returned else 'unprovided_or_invented_source')
            for incident in (final or {}).get('similar_incidents', []):
                if incident.get('id') not in returned: issues.append('invented_or_unreturned_incident_id')
                elif incident.get('evidence_ref') != 'history.json': issues.append('returned_incident_bad_source_namespace')
            final_api = r['api_trace'][-1]
            if final_api.get('response', {}).get('done_reason')=='length': issues.append('generation_token_limit_reached')
            same = (not errors)==r['schema_valid'] and invalid==r['invalid_evidence_references']
            # Old evidence_valid=True on malformed JSON is a bookkeeping defect; scoring already normalized it.
            bookkeeping = not r['schema_valid'] and r['evidence_valid']
            counts.update(issues)
            cohort = case['cohort']
            counts[f'{cohort}_raw_correct'] += r.get('proposed_category')==case['expected']
            counts[f'{cohort}_fully_valid_correct'] += r['status']=='passed' and r.get('proposed_category')==case['expected']
            rows.append(dict(model=model, run_id=case['run_id'], name=case['name'], expected=case['expected'],
                prediction=r.get('proposed_category'), cohort=cohort, tool_calls=r['tool_calls'],
                consulted=[t['tool'] for t in r['tool_trace']], issues=issues,
                validator_reproduced=same, malformed_json_evidence_flag_defect=bookkeeping,
                final=final, trace=str(path.relative_to(LAB/'results'))))
        aggregate[model] = dict(counts)
    baseline = {}
    for policy in ('baseline', 'agent'):
        baseline[policy] = {cohort: sum(read(OLD/'diagnostics'/'1'/c['run_id']/f'{policy}.json')['proposed_category']==c['expected'] for c in references if c['cohort']==cohort) for cohort in ('known','novel')}
    preservation = {str(p.relative_to(LAB)): sha(p) for folder in (LAB/'results'/'wsl-20261002', OLD, LAB/'results'/'llm-20261002'/'standalone') for p in folder.rglob('*') if p.is_file()}
    preservation['results/REPORT.md'] = sha(LAB/'results'/'REPORT.md')
    result = dict(historical_baseline=baseline, aggregate=aggregate, rows=rows,
                  original_cases_new_role='development_and_regression', preserved_artifact_sha256=preservation,
                  demonstrated_interface_defects=['Tool content lacks explicit evidence/source ID envelope',
                    'Source filename namespace confused with retrieved incident ID namespace',
                    'Validator error merges unprovided references and nonexact/misattributed quotes',
                    'Malformed final JSON can retain evidence_valid=True; historical evaluator already excluded it'],
                  not_proven=['No demonstrated native message transport corruption; round trips worked',
                    'No demonstration that a specific wording change alone causes improved diagnostic accuracy',
                    'Empty content in earlier standalone v2 remains unexplained without retained raw thinking/server parser output'])
    save(RESULTS/'audit-before-changes.json', result)
    save(RESULTS/'development-cases.json', [dict(c, role='development_and_regression') for c in references])
    return result


if __name__=='__main__':
    r=audit(); print(json.dumps(dict(baseline=r['historical_baseline'],aggregate=r['aggregate'],
        validator_reproduced=all(x['validator_reproduced'] for x in r['rows']),
        llama_known=[dict(name=x['name'],prediction=x['prediction'],tools=x['consulted'],final=x['final']) for x in r['rows'] if x['model'].startswith('llama') and x['cohort']=='known']),indent=2))
