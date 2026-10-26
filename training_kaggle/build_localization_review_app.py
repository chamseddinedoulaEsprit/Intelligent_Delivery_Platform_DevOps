"""Build a local, human-operated review page for frozen review packets."""
import argparse
import hashlib
import json
from pathlib import Path


def build(packets: Path, out: Path, audit: Path | None = None):
    raw = packets.read_bytes()
    rows = [json.loads(line) for line in raw.decode('utf-8').splitlines() if line.strip()]
    audit_by_id = {}
    if audit and audit.exists():
        audit_by_id = {r['sample_id']: r for r in
            (json.loads(line) for line in audit.read_text(encoding='utf-8').splitlines() if line.strip())}
    cases = []
    for row in rows:
        cases.append({'sample_id': row['sample_id'], 'split': row['split'],
            'repository_id': row['repository_id'], 'incident_id': row['input']['incident_id'],
            'input_sha256': row['input_sha256'], 'input': row['input'],
            'proposed_response': row['candidate_answer'], 'reference': row.get('reference'),
            'audit': audit_by_id.get(row['sample_id'], {}),
            'previous_answer_schema_errors': row.get('previous_answer_schema_errors', [])})
    embedded = json.dumps(cases, ensure_ascii=False, separators=(',', ':'))
    embedded = embedded.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    packets_sha = hashlib.sha256(raw).hexdigest()
    page = r'''<!doctype html>
<html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Revue humaine — profil 2.03</title>
<style>
body{font:16px system-ui;margin:1.2rem auto;max-width:1250px;padding:0 1rem;color:#172033}header{position:sticky;top:0;background:#fff;padding:.8rem;border-bottom:1px solid #ccd;z-index:2}main{display:grid;grid-template-columns:300px 1fr;gap:1rem}nav{max-height:75vh;overflow:auto}button,select,input,textarea{font:inherit}button{padding:.45rem .7rem;margin:.2rem;cursor:pointer}nav button{display:block;width:100%;text-align:left}pre,textarea{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f5f8;padding:.8rem;border:1px solid #ccd;border-radius:5px}textarea{width:98%;min-height:10rem}section{border:1px solid #ccd;border-radius:7px;padding:1rem;margin:.7rem 0}.grid{display:grid;grid-template-columns:1fr 1fr;gap:.7rem}.warn{background:#fff4d6;padding:.7rem}.done{color:#146c43;font-weight:600}.small{font-size:.9rem;color:#445}label{display:block;margin:.4rem 0}input[type=text],select{padding:.35rem;max-width:100%}@media(max-width:850px){main{grid-template-columns:1fr}nav{max-height:30vh}}
</style>
<header><b>Revue humaine du profil 2.03</b> — <span id="counts"></span>
<div class="grid"><label>Nom du relecteur (à renseigner par la personne qui relit)<br><input id="reviewer" type="text" autocomplete="name"></label>
<div><button id="export">Télécharger les décisions JSON</button><label>Reprendre un export précédent<br><input id="import" type="file" accept="application/json"></label><button id="clear">Effacer les décisions locales de cette version</button>
<p class="small">Les décisions sont conservées dans ce navigateur et liées aux empreintes affichées. L’export reste en attente tant que tu n’as pas décidé explicitement.</p></div></div></header>
<label>Filtrer les dossiers<br><input id="filter" type="text" placeholder="ID, projet ou statut"></label>
<main><nav id="list"></nav><article id="detail"><p>Choisis un dossier dans la liste.</p></article></main>
<script>
const CASES=__CASES__;
const SOURCE_SHA=__SHA__;
const KEY='localization-review-v2:'+SOURCE_SHA;
let storageOk=true;let state={};try{state=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){storageOk=false;}
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pretty=x=>JSON.stringify(x,null,2);
function renderList(){document.querySelector('#counts').textContent=CASES.length+' dossiers · '+Object.values(state).filter(x=>x.status!=='pending').length+' décidés · sha256 source '+SOURCE_SHA.slice(0,12)+'…';
 const query=document.querySelector('#filter').value.toLowerCase();document.querySelector('#list').innerHTML=CASES.map((c,i)=>({c,i,status:state[c.sample_id]?.status||'pending'})).filter(x=>(x.c.incident_id+' '+x.c.repository_id+' '+x.status).toLowerCase().includes(query)).map(x=>'<button data-i="'+x.i+'">'+esc(x.c.incident_id)+' · '+esc(x.c.split)+' · '+esc(x.status)+'</button>').join('');
 document.querySelectorAll('#list button').forEach(b=>b.onclick=()=>renderCase(Number(b.dataset.i)));}
function renderCase(i){const c=CASES[i],saved=state[c.sample_id]||{};const answer=saved.response||c.proposed_response;const cited=(c.input.evidence||[]).filter(e=>(answer.evidence_ids||[]).includes(e.id));
 document.querySelector('#detail').innerHTML='<h2>'+esc(c.incident_id)+' — '+esc(c.split)+' / '+esc(c.repository_id)+'</h2>'+
 '<p>Entrée SHA256: <code>'+esc(c.input_sha256)+'</code> · Proposition initiale: '+esc(c.proposed_response.status)+' · Anciennes erreurs de schéma: '+esc(c.previous_answer_schema_errors.join(', ')||'aucune')+'</p>'+
 '<section><h3>Réponse à relire ou modifier</h3><textarea id="response">'+esc(pretty(answer))+'</textarea></section>'+
 '<section><h3>Preuves citées</h3><pre>'+esc(pretty(cited))+'</pre><details><summary>Voir toute l’entrée réellement donnée au modèle</summary><pre>'+esc(pretty(c.input))+'</pre></details></section>'+
 '<section><h3>Audit et limites</h3><pre>'+esc(pretty(c.audit))+'</pre><div class="warn">La référence de patch ci-dessous est séparée ; elle peut signaler une supervision faible et ne prouve pas la cause.</div><details><summary>Référence de patch — ne pas l’utiliser comme preuve causale</summary><pre>'+esc(pretty(c.reference))+'</pre></details></section>'+
 '<section><h3>Ta décision pour ce dossier</h3><label>Statut<br><select id="status"><option value="pending">En attente</option><option value="approved">Approuver après revue</option><option value="needs_revision">À corriger davantage</option><option value="rejected">Rejeter</option></select></label>'+
 '<label>Support de l’explication<br><select id="support"><option value="">Choisir…</option><option>SUPPORTED</option><option>PARTIALLY_SUPPORTED</option><option>INSUFFICIENT_EVIDENCE</option></select></label>'+
 '<label>Revue de licence pour cet usage SFT<br><select id="license"><option value="pending">À examiner</option><option value="approved">Compatible après revue</option><option value="rejected">Ne pas utiliser</option></select></label>'+
 '<label>Revue de confidentialité<br><select id="privacy"><option value="pending">À examiner</option><option value="approved">Acceptable après revue</option><option value="rejected">Donnée à exclure</option></select></label>'+
 '<label>Justification<br><textarea id="justification" style="min-height:5rem">'+esc(saved.justification||'')+'</textarea></label><button id="save">Enregistrer cette décision</button><span id="message"></span></section>';
 document.querySelector('#status').value=saved.status||'pending';document.querySelector('#support').value=saved.support_label||'';document.querySelector('#license').value=saved.license_review||'pending';document.querySelector('#privacy').value=saved.privacy_review||'pending';
 document.querySelector('#save').onclick=()=>{let response;try{response=JSON.parse(document.querySelector('#response').value)}catch(e){return alert('La réponse doit être un JSON valide.')}
 const status=document.querySelector('#status').value,reviewer=document.querySelector('#reviewer').value.trim(),justification=document.querySelector('#justification').value.trim(),support=document.querySelector('#support').value,license=document.querySelector('#license').value,privacy=document.querySelector('#privacy').value;
 const shape=['authorizes_execution','confidence','evidence_ids','explanation','ranked_files','status','task'].sort().join(','),keys=Object.keys(response).sort().join(','),files=response.ranked_files,ids=response.evidence_ids,allowedFiles=new Set(c.input.tool_outputs.candidates.map(x=>x.file)),allowedIds=new Set(c.input.evidence.map(x=>x.id));
 if(keys!==shape||response.task!=='fault_localization'||!['candidate','insufficient_evidence'].includes(response.status)||!Array.isArray(files)||!Array.isArray(ids)||!files.every(x=>typeof x==='string'&&allowedFiles.has(x))||new Set(files).size!==files.length||!ids.every(x=>typeof x==='string'&&allowedIds.has(x))||new Set(ids).size!==ids.length||response.confidence!==null||response.authorizes_execution!==false||typeof response.explanation!=='string'||!response.explanation.trim()||(response.status==='candidate'&&(!files.length||!ids.length))||(response.status==='insufficient_evidence'&&files.length))return alert('Réponse non conforme : vérifie le schéma, les fichiers candidats et les preuves citées.');
 if(status==='approved'&&((response.status==='insufficient_evidence'&&support!=='INSUFFICIENT_EVIDENCE')||(response.status==='candidate'&&support==='INSUFFICIENT_EVIDENCE')))return alert('Le statut de support contredit la réponse candidate ou l’abstention.');
 if(status==='approved'&&(!reviewer||!justification||!support||license!=='approved'||privacy!=='approved'))return alert('Pour approuver, renseigne le relecteur, la justification, le support et les revues licence/confidentialité.');
 state[c.sample_id]={sample_id:c.sample_id,input_sha256:c.input_sha256,status,response,support_label:support||null,reviewer:status==='approved'?reviewer:null,reviewed_at:status==='approved'?new Date().toISOString():null,justification:justification||null,license_review:license,privacy_review:privacy};
 try{localStorage.setItem(KEY,JSON.stringify(state));document.querySelector('#message').textContent=' Enregistré dans le navigateur.'}catch(e){document.querySelector('#message').textContent=' En mémoire seulement : télécharge régulièrement le JSON.'}document.querySelector('#message').className='done';renderList();};}
document.querySelector('#export').onclick=()=>{const decisions=CASES.map(c=>state[c.sample_id]||{sample_id:c.sample_id,input_sha256:c.input_sha256,status:'pending',response:null,support_label:null,reviewer:null,reviewed_at:null,justification:null,license_review:'pending',privacy_review:'pending'});
 const blob=new Blob([JSON.stringify({source_packets_sha256:SOURCE_SHA,decisions},null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='review_decisions.json';a.click();URL.revokeObjectURL(a.href);};
document.querySelector('#import').onchange=async e=>{try{const data=JSON.parse(await e.target.files[0].text());if(data.source_packets_sha256!==SOURCE_SHA)throw Error('Cette revue porte sur une autre version des dossiers.');const valid=new Set(CASES.map(c=>c.sample_id));state={};for(const d of data.decisions||[]){const item=CASES.find(c=>c.sample_id===d.sample_id);if(!item||item.input_sha256!==d.input_sha256)throw Error('Dossier inconnu ou empreinte périmée : '+d.sample_id);state[d.sample_id]=d;}try{localStorage.setItem(KEY,JSON.stringify(state))}catch(e){}renderList();alert('Décisions importées.');}catch(err){alert('Import refusé : '+err.message)}};
document.querySelector('#clear').onclick=()=>{if(confirm('Effacer les décisions locales liées à cette version ?')){try{localStorage.removeItem(KEY)}catch(e){}state={};renderList();document.querySelector('#detail').innerHTML='<p>Choisis un dossier dans la liste.</p>';}}
try{document.querySelector('#reviewer').value=localStorage.getItem(KEY+':reviewer')||'';document.querySelector('#reviewer').onchange=e=>localStorage.setItem(KEY+':reviewer',e.target.value.trim())}catch(e){}document.querySelector('#filter').oninput=renderList;renderList();
</script></html>'''
    page = page.replace('__CASES__', embedded).replace('__SHA__', json.dumps(packets_sha))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding='utf-8')
    return {'rows': len(rows), 'source_packets_sha256': packets_sha, 'out': str(out)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packets', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--audit', type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.packets, args.out, args.audit), ensure_ascii=False, indent=2))
