"""Additional checks for registered numeric scores; preserves original proposals."""
import math
import re
import unicodedata
from .semantic import review as original_review

SCORED_IDEAS={'1.02','2.06','3.01','3.02'}

def review(aid,p,calculation,proposal,evidence,reference,require_claims=True):
    result=original_review(aid,p,calculation,proposal,evidence,reference,require_claims)
    computed=calculation['computed'];data=computed.get('data',{});score=data.get('class_score')
    available=(not computed.get('required') and type(score) in (int,float) and math.isfinite(score)
               and 0<=score<=1 and bool(data.get('model_version')))
    if aid in SCORED_IDEAS and available and proposal.get('decision')!='scored':
        result['issues'].append({'code':'available_score','message':
          f"Le modèle propose {proposal.get('decision')}, mais class_score={score} existe avec une version enregistrée. Non calibré ou fictif ne signifie pas absent."})
        result['semantic_status']='contradiction_detected'
    if aid=='2.01' and computed.get('decision')=='bounded':
        text=''.join(c for c in unicodedata.normalize('NFD',proposal.get('reason','').lower()) if unicodedata.category(c)!='Mn')
        # A targeted guard for claims of missing proofs, not a general semantic verifier.
        if re.search(r"(?:preuve|controle|portee|backup|sauvegarde|precondition|restauration).{0,90}(?:n['’]est pas (?:disponible|fourni)|manqu|absent|inconnu)",text):
            result['issues'].append({'code':'bounded_missing_check','message':
                'Le texte annonce une preuve manquante, mais bounded exige les quatre contrôles fournis satisfaits.'})
            result['semantic_status']='contradiction_detected'
    if aid in ('1.07','1.08') and data.get('matches') and not computed.get('required'):
        expected='retrieved' if aid=='1.07' else 'recommendations'
        if proposal.get('decision')!=expected:
            result['issues'].append({'code':'retrieval_available','message':
                'Des correspondances sont disponibles dans le résultat consulté ; les déclarer absentes contredit cette preuve.'})
            result['semantic_status']='contradiction_detected'
    if aid=='2.08':
        text=proposal.get('reason','').lower()
        claimed=re.search(r'(?:les|ces)\s+(deux|trois|\d+)\s+(?:candidats|actions)\s+sont admissibles',text)
        if claimed:
            counts={'deux':2,'trois':3};token=claimed[1]
            count=counts[token] if token in counts else int(token)
            if count!=len(data.get('ranked',[])):
                result['issues'].append({'code':'admissible_count','message':'Le nombre d’actions annoncées admissibles ne correspond pas au classement après filtre de politique.'})
                result['semantic_status']='contradiction_detected'
    if aid=='3.05':
        text=proposal.get('reason','').lower()
        if re.search(r'(?:tout le monde|tous|anyone).{0,80}(?:se connecter|connect).{0,60}(?:sans authentification|without authentication)',text):
            result['issues'].append({'code':'network_not_authentication','message':'Une règle de réseau ouverte ne prouve pas un accès SSH sans authentification.'})
            result['semantic_status']='contradiction_detected'
    available_outputs={'2.02':('facts','evidence_dossier'),'4.04':('cohorts','descriptive'),'4.05':('estimated_breach_fraction','sla_estimate'),
        '4.09':('duration_min','critical_path'),'4.10':('potentially_affected','impact_mapped')}
    if aid in available_outputs and not computed.get('required'):
        field,expected=available_outputs[aid]
        if field in data and proposal.get('decision')!=expected:
            result['issues'].append({'code':'computed_result_available','message':
                'Le résultat spécialisé est disponible ; ses limites ne le rendent pas absent.'})
            result['semantic_status']='contradiction_detected'
    return result
