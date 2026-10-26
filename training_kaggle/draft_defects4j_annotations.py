"""Conservative annotation drafts from input evidence only; never approval."""
import argparse
import html
import json
from collections import Counter
from pathlib import Path
from training_kaggle.evidence_contract import validate_response


def draft(packet):
    request = packet['input']
    candidates = request['tool_outputs']['candidates']
    files = sorted({c['file'] for c in candidates})
    traces = [e for e in request['evidence'] if e['source']=='local_reproduction']
    observed = next((line for line in traces[0]['content'].splitlines() if line and not line.startswith(('---','\t'))), '') if traces else ''
    response = {'task': request['task'], 'confidence': None,
        'evidence_ids': [e['id'] for e in traces], 'authorizes_execution': False,
        'limitations': 'Les appels et frames observés ne prouvent ni une cause unique ni la méthode fautive. La sélection de candidats est heuristique.'}
    if len(files)==1 and traces:
        methods = ', '.join(sorted({c['method'] for c in candidates}))
        response.update(status='candidate', decision={'component':files[0], 'level':'file'},
            explanation=f'Erreur observée : {observed}. Le seul fichier présent dans les candidats extraits est {files[0]} (méthodes : {methods}). Il est proposé pour investigation, sans confirmation de causalité.')
        response['evidence_ids'] += [e['id'] for e in request['evidence'] if e['source']=='buggy_source_excerpt']
    else:
        response.update(status='insufficient_evidence', decision=None,
            explanation=f'Erreur observée : {observed or "trace indisponible"}. Les preuves extraites ne permettent pas de sélectionner un composant responsable unique parmi les candidats.',
            required_evidence=['Couverture des méthodes par les tests échoués et réussis',
                               'Analyse des appels et vérification du comportement attendu'])
    response['evidence_ids'] = list(dict.fromkeys(response['evidence_ids']))
    return response


def build(source, out):
    out=Path(out)
    out.mkdir(parents=True, exist_ok=False)
    packets=[json.loads(s) for s in Path(source).read_text(encoding='utf-8').splitlines() if s.strip()]
    rows=[]
    sections=[]
    for packet in packets:
        answer=draft(packet)
        checks=validate_response(packet['input'], answer)
        if checks['errors']:
            raise ValueError((packet['sample_id'],checks['errors']))
        packet['annotation']={'status':'pending', 'reviewer':None,
            'provenance':'automatic_conservative_draft', 'draft_response':answer,
            'expected_output':None, 'support_label':None, 'contract_check':checks,
            'review_checklist':['Comparer les signatures des traces officielles et locales',
                'Vérifier chaque affirmation et les preuves citées',
                'Confirmer la granularité et l’abstention', 'Vérifier la licence du projet']}
        packet['training_approved']=False
        rows.append(packet)
        escaped=lambda value: html.escape(json.dumps(value,ensure_ascii=False,indent=2))
        sections.append('<details><summary>'+html.escape(packet['sample_id'])+' — '+answer['status']+'</summary>'
            '<h3>Brouillon automatique à vérifier</h3><pre>'+escaped(answer)+'</pre>'
            '<h3>Entrée et preuves</h3><pre>'+escaped(packet['input'])+'</pre>'
            '<h3>Référence réservée à la revue</h3><pre>'+escaped(packet['reference'])+'</pre></details>')
    (out/'annotation_drafts.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    (out/'review.html').write_text('<!doctype html><html lang="fr"><meta charset="utf-8"><title>Revue Defects4J</title>'
        '<style>body{font-family:system-ui;max-width:1100px;margin:30px auto}pre{white-space:pre-wrap;background:#f3f5f7;padding:15px}details{border:1px solid #aaa;padding:14px;margin:12px 0}</style>'
        '<h1>Revue des brouillons Defects4J</h1><p>Toutes les annotations sont en attente. Aucun exemple approuvé pour entraînement. '
        'Les références de patch sont visibles ici pour la revue et restent hors des entrées Qwen.</p>'+''.join(sections)+'</html>',encoding='utf-8')
    manifest={'rows':len(rows),'draft_statuses':dict(Counter(r['annotation']['draft_response']['status'] for r in rows)),
        'splits':dict(Counter(r['split'] for r in rows)), 'approved_rows':0,
        'training_executed':False,'expert_validated':False,
        'note':'Drafts use input only. No target reference chooses the response. Human support labels are unassigned.'}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',required=True)
    parser.add_argument('--out',required=True)
    args=parser.parse_args()
    print(json.dumps(build(args.source,args.out),indent=2))
