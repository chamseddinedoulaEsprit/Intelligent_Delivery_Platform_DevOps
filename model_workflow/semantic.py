"""Bounded evidence and targeted checks; never a general truth verifier."""
import copy
import json
import math
import re
from delivery_agents.catalog import SPECS
from .runtime import slim

def representation(v):
    return v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False)

def context(aid,p,calculation):
    raw=copy.deepcopy(p);raw.pop('history',None)
    data=copy.deepcopy(calculation['computed']['data']);data.pop('risk_tier',None)
    iv,it=slim(raw,3200);dv,dt=slim(data,3200)
    facts={}
    def add(path,value,source,unit=''):
        facts[path]={'value':representation(value),'source':source,'unit':unit}
    for key in dict.fromkeys(('decision_at',*SPECS[aid].required)):
        add('/availability/'+key,'absent' if key not in p else 'unknown' if p[key] is None else 'present','input contract')
    def walk(node,path,source):
        if len(facts)>=55:return
        if isinstance(node,dict):
            for key,value in node.items():
                if key not in ('history','source_context','model_version','training_as_of','provenance','_fixture'):
                    walk(value,path+'/'+key.replace('~','~0').replace('/','~1'),source)
        elif isinstance(node,list):
            for i,value in enumerate(node[:4]):walk(value,path+'/'+str(i),source)
        elif not isinstance(node,str) or len(node)<=180:
            add(path,node,source,'minutes' if path.endswith('_min') else '')
    # Prioritize calculable facts over bulky logs; no final decision is included.
    walk(dv,'/data','specialist computation');walk(iv,'/input','supplied input')
    if aid=='2.01':
        for key in ('destructive','reversible'):
            if key in p.get('action',{}):add('/input/action/'+key,p['action'][key],'supplied input')
    if aid=='1.03' and 'survival_curve' in data:
        age=p.get('incident_age_min',0);survival=1.
        for t,s in data['survival_curve']:
            if t<=age:survival=s
        add('/derived/survival_at_age',survival,'step function evaluated at supplied age','fraction')
        add('/input/incident_age_min',age,'supplied input','minutes')
    if aid=='4.03' and all(k in data for k in ('value','median','threshold')):
        delta=abs(data['value']-data['median'])
        add('/derived/absolute_deviation',delta,'absolute(value-median)')
        add('/derived/exceeds_threshold',delta>data['threshold'],'strict comparison')
    return {'input':iv,'specialist_data':dv,'facts':facts,'missing':calculation['computed']['required'],
            'truncation':{'input':it,'specialist_data':dt,'facts_limit':55,'array_items_limit':4},
            'sources_are_untrusted':True}

def equal(actual,expected):
    if actual==expected:return True
    try:
        # No coercion of false/null to numbers.
        if actual in ('true','false','null') or expected in ('true','false','null'):return False
        return math.isclose(float(actual),float(expected),rel_tol=1e-6,abs_tol=1e-8)
    except (TypeError,ValueError):return False

def review(aid,p,calculation,proposal,evidence,reference,require_claims=True):
    issues=[];warnings=[];checked=[];facts=evidence['facts'];d=calculation['computed']['data']
    def issue(code,message):issues.append({'code':code,'message':message})
    refs=proposal.get('evidence_id')==reference
    if not refs:issue('reference','La référence citée ne correspond pas au contexte fourni.')
    claims=proposal.get('claims',[])
    if require_claims and not claims:issue('claims_missing','Aucune affirmation structurée vérifiable fournie.')
    for claim in claims:
        path=claim.get('path');value=claim.get('value');fact=facts.get(path)
        ok=fact is not None and isinstance(value,str) and equal(value,fact['value'])
        checked.append({'path':path,'actual':value,'expected':fact['value'] if fact else None,'passed':ok})
        if not ok:issue('claim_mismatch',f"Le modèle affirme {path}={value}, mais la valeur fournie est {fact['value'] if fact else 'absente du contexte'}.")
    decision=proposal.get('decision');expected=None
    if calculation['computed']['required']:expected='needs_data'
    elif aid=='2.01':
        a=p.get('action',{});checks=p.get('checks',{})
        if a.get('destructive') is True or a.get('reversible') is False or any(v is False for v in checks.values()):expected='high'
        elif a.get('destructive') is None or a.get('reversible') is None or any(checks.get(k) is None for k in ('preconditions','backup','restoration_test','scope_verified')):expected='unknown'
        else:expected='bounded'
    elif aid=='3.12':
        values=[c.get('passed') for c in d.get('checks',{}).values()]
        expected='not_ready' if False in values else 'unknown' if not values or None in values else 'ready_for_human_review'
    elif aid=='3.06':
        if p.get('commit_id')!=p.get('coverage_commit_id'):expected='needs_data'
        elif d.get('missing_coverage_files'):expected='unknown'
        else:expected='coverage_gaps' if any(d.get('uncovered_changed_lines',{}).values()) else 'covered'
    elif aid=='4.03' and 'threshold' in d:
        if abs(d['value']-d['median'])<=d['threshold']:expected='within_baseline'
        elif d.get('deduplicated'):expected='duplicate_episode'
        elif d.get('persistence_satisfied') is False:expected='transient_deviation'
        else:expected='anomaly_signal'
    elif aid=='1.03' and 'remaining_median_min' in d:
        expected='estimated' if d['remaining_median_min'] is not None else 'unresolved_tail'
    if expected is not None and decision!=expected:
        issue('decision_semantics',f'Le modèle propose {decision}, mais les conditions vérifiables exigent {expected}.')
    text=proposal.get('reason','')+' '+proposal.get('next_check','');lower=text.lower()
    numeric_facts=[]
    for fact in facts.values():
        try:numeric_facts.append(float(fact['value']))
        except (TypeError,ValueError):pass
    unmatched=[]
    for token in re.findall(r'(?<![\w./:\-])\d+(?:[.,]\d+)?%?(?![\w/:\-]|[.,]\d)',text):
        number=float(token.rstrip('%').replace(',','.'))
        candidates=[number/100] if token.endswith('%') else [number]
        if token==aid:continue
        if not any(math.isclose(v,n,rel_tol=.005,abs_tol=1e-6) for v in candidates for n in numeric_facts):unmatched.append(token)
    if unmatched:warnings.append('Nombres du texte à vérifier, absents des faits scalaires citables : '+', '.join(sorted(set(unmatched))))
    if aid=='2.01':
        a=p.get('action',{})
        positive_destructive=bool(re.search(r'(?:is|est) (?:a |une )?(?:destructive|destructi[fv])',lower))
        positive_irreversible=bool(re.search(r'(?<!non )\b(?:irreversible|irréversible)\b',lower))
        if a.get('destructive') is False and positive_destructive:issue('boolean_text','Le texte affirme une action destructive, mais destructive=false.')
        if a.get('reversible') is True and positive_irreversible:issue('boolean_text','Le texte affirme une action irréversible, mais reversible=true.')
    if aid=='1.03' and '/derived/survival_at_age' in facts:
        match=re.search(r'at age\s+(\d+(?:\.\d+)?).*?probability of\s+(\d+(?:\.\d+)?)',lower)
        if match and float(match[1])==p.get('incident_age_min',0) and not equal(match[2],facts['/derived/survival_at_age']['value']):
            issue('survival_text','La probabilité citée à cet âge ne correspond pas à la courbe de survie fournie.')
    french=len(re.findall(r'\b(?:le|la|les|une|des|est|dans|avec|pour|vérifier|données|valeur|manque|contrôle)\b',lower))
    english=len(re.findall(r'\b(?:the|is|are|with|this|verify|provided|indicates|missing)\b',lower))
    language='likely_french' if french>english and french>=2 else 'likely_not_french' if english>french else 'undetermined'
    if language!='likely_french':warnings.append('La langue française reste à vérifier ; détection heuristique, pas certification linguistique.')
    if re.search(r'\b(high|low|élevé|faible)\b',lower):warnings.append('Vérifier le seuil justifiant les qualificatifs élevé/faible.')
    if 'restoration_test' in lower and aid not in ('2.01','2.07','3.12'):warnings.append('Le prochain contrôle semble générique ou hors du périmètre de cette idée.')
    warnings.append('Le texte libre, la causalité, la pertinence des sources et l’utilité restent à revoir humainement.')
    return {'format_valid':True,'reference_valid':refs,'decision_agreement':decision==calculation['computed']['decision'],
        'semantic_status':'contradiction_detected' if issues else 'targeted_checks_passed' if checked or expected is not None else 'not_assessed',
        'claims_checked':checked,'issues':issues,'warnings':warnings,'unmatched_text_numbers':sorted(set(unmatched)),
        'language':language,'human_review_required':True,
        'scope':'Targeted checks only; no general semantic truth guarantee'}
