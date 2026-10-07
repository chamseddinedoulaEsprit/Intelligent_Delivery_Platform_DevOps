"""Additional checks for registered numeric scores; preserves original proposals."""
import math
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
    return result
