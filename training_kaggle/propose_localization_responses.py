"""Offer evidence-bound investigation drafts, without semantic approval."""
import argparse
import hashlib
import html
import json
from pathlib import Path

from training_kaggle.evaluate_frozen_localization import SYSTEM, validate


def propose(queue, out):
    source = Path(queue)
    rows = [json.loads(line) for line in source.read_text(encoding='utf-8').splitlines() if line.strip()]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    proposed = []
    for old in rows:
        request = old['input']
        evidence = request['evidence']
        trace = next((item for item in evidence if item.get('source') == 'local_reproduction'), None)
        candidates = request['tool_outputs']['candidates']
        previous = old.get('previous_proposed_response') or old.get('proposed_response') or {}
        preferred = previous.get('ranked_files') or []
        # The previous weak label is consulted only for the proposed answer.
        # The already-frozen model input was selected independently.
        ordered = sorted(candidates, key=lambda c: (c['file'] not in preferred, c.get('rank', 999)))
        selected = next((c for c in ordered if any(e.get('id') == c.get('evidence_id')
                        and e.get('file') == c['file'] for e in evidence)), None)
        if selected is not None and trace is not None:
            file = selected['file']
            answer = {'task': 'fault_localization', 'status': 'candidate', 'ranked_files': [file],
                'evidence_ids': [trace['id'], selected['evidence_id']],
                'explanation': ('La trace atteste l’échec ; l’extrait de ' + file +
                    ' présente un candidat à examiner. Le lien causal reste à vérifier.'),
                'confidence': None, 'authorizes_execution': False}
            basis = 'trace_plus_buggy_source_investigation_candidate'
        else:
            answer = {'task': 'fault_localization', 'status': 'insufficient_evidence',
                'ranked_files': [], 'evidence_ids': [],
                'explanation': ('Aucun extrait de code candidat avec une preuve de provenance '
                    'exploitable ne permet de proposer un fichier ; une recherche complémentaire est nécessaire.'),
                'confidence': None, 'authorizes_execution': False}
            basis = 'no_candidate_with_citable_source'
        problems = validate(json.dumps(answer, ensure_ascii=False), request)[1]
        if problems:
            raise ValueError(f"Invalid proposal {request['incident_id']}: {problems}")
        messages = [{'role':'system','content':SYSTEM},
                    {'role':'user','content':json.dumps(request, ensure_ascii=False)},
                    {'role':'assistant','content':json.dumps(answer, ensure_ascii=False)}]
        proposed.append({'sample_id':old['sample_id'], 'split':old['split'],
            'repository_id':old['repository_id'], 'family_id':old['family_id'],
            'source_revision':old['source_revision'], 'input':request,
            'reference':old.get('reference'), 'candidate_answer':answer,
            'draft_messages':messages, 'proposal_basis':basis,
            'previous_answer':previous,
            'previous_answer_schema_errors':old.get('context_selection', {}).get(
                'prior_response_schema_errors_after_selection', []),
            'input_sha256':hashlib.sha256(messages[1]['content'].encode('utf-8')).hexdigest(),
            'candidate_answer_sha256':hashlib.sha256(messages[2]['content'].encode('utf-8')).hexdigest(),
            'selection':old.get('context_selection', {}),
            'semantic_support':'unreviewed', 'causal_validity':'unverified',
            'annotation':{'status':'pending','reviewer':None,'expected_output':None},
            'training_approved':False})
    output = out/'review_packets.jsonl'
    output.write_text(''.join(json.dumps(x, ensure_ascii=False)+'\n' for x in proposed), encoding='utf-8')
    panels=[]
    for row in proposed:
        esc=lambda obj:html.escape(json.dumps(obj, ensure_ascii=False, indent=2))
        panels.append('<details><summary>'+html.escape(row['input']['incident_id'])+ '</summary>'+
            '<p>Proposition automatique à examiner ; causalité et licence non validées.</p>'+
            '<h3>Réponse proposée</h3><pre>'+esc(row['candidate_answer'])+'</pre>'+
            '<h3>Preuves disponibles</h3><pre>'+esc(row['input'])+'</pre>'+
            '<h3>Ancienne réponse et points à revoir</h3><pre>'+esc({
                'previous_answer':row['previous_answer'], 'schema_errors':row['previous_answer_schema_errors'],
                'selection':row['selection']})+'</pre>'+
            '<h3>Référence de correctif, hors entrée du modèle</h3><pre>'+esc(row['reference'])+'</pre>'+
            '<p>Décision humaine requise : preuves, fichier, explication, abstention, licence et données personnelles.</p></details>')
    (out/'review.html').write_text('<!doctype html><meta charset="utf-8"><title>Revue 2.03</title>'+
        '<style>body{font:16px system-ui;margin:2rem;max-width:1100px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f4f6;padding:1rem}details{margin:1rem 0}</style>'+
        '<h1>Revue des réponses de localisation</h1><p>Aucune réponse approuvée automatiquement.</p>'+''.join(panels),
        encoding='utf-8')
    decisions={'source_packets_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
        'decisions':[{'sample_id':r['sample_id'],'input_sha256':r['input_sha256'],
            'status':'pending','response':None,'reviewer':None,'reviewed_at':None,
            'justification':None,'license_review':'pending','privacy_review':'pending'} for r in proposed]}
    (out/'review_decisions_template.json').write_text(json.dumps(decisions, indent=2), encoding='utf-8')
    summary={'rows':len(proposed), 'candidate_proposals':sum(r['candidate_answer']['status']=='candidate' for r in proposed),
        'abstention_proposals':sum(r['candidate_answer']['status']=='insufficient_evidence' for r in proposed),
        'previous_answers_with_schema_errors':sum(bool(r['previous_answer_schema_errors']) for r in proposed),
        'approved_rows':0, 'source_queue_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'review_packets_sha256':decisions['source_packets_sha256'], 'training_executed':False}
    (out/'manifest.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    return summary


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--queue', required=True);p.add_argument('--out', required=True)
    a=p.parse_args()
    print(json.dumps(propose(a.queue,a.out), indent=2))
