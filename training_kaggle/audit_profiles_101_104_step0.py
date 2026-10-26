"""Offline, additive inventory. No training, dataset download, installation or LLM call."""
import argparse
import collections
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
IDEAS=('1.01','1.04')
SOURCES=(
    'delivery_agents/catalog.py','delivery_agents/operations.py','platform_lab/contracts.py',
    'model_workflow/server.py','model_workflow/profiles.py','model_workflow/review_v21.py',
    'model_workflow/idea_revisions.py','lab/llm.py','explainer_core/app_client.py',
    'training_kaggle/selected-campaign-registry-real-v3-20261012.json',
    'training_kaggle/selected-campaign-execution-20261012/campaign-status.json',
    'training_kaggle/SELECTED_15_CONTRACT_PILOTS_STATUS_20261012.md',
    'training_kaggle/SELECTED_NEXT_PUBLIC_TRAINING_20261012.md',
    'training_kaggle/results/selected-repair-audit-20261012/kaggle-status.json',
    'lab/results/review-v2-20261005/final01/paired-all.json',
    'idp-multitask-20261008-195130/manifest.json',
    'idp-multitask-20261008-195130/training_metrics.json',
    'idp-multitask-20261008-195130/test_metrics.json',
    'idp-multitask-20261008-195130/adapter/adapter_config.json',
    'idp-multitask-20261008-195130/adapter/adapter_model.safetensors',
)


def sha(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()


def read(relative): return json.loads((ROOT/relative).read_text(encoding='utf-8'))


def audit(out):
    from model_workflow.review_v21 import profile
    out=Path(out).resolve()
    if not out.is_relative_to(ROOT): raise ValueError('Output must be inside repository')
    out.mkdir(parents=True,exist_ok=False)
    profiles={aid:{key:profile(aid).get(key) for key in
        ('id','base','alias','profile_version','training','weights_fine_tuned','method')} for aid in IDEAS}
    registry=read('training_kaggle/selected-campaign-registry-real-v3-20261012.json')
    registry={p['profile_id']:p for p in registry['profiles'] if p['profile_id'] in IDEAS}
    manifest=read('idp-multitask-20261008-195130/manifest.json')
    counts={}; corpus_checks={}
    source_paths=list(SOURCES)
    for split,filename in (('train','train.jsonl'),('validation','validation.jsonl'),('test','test.jsonl')):
        path=ROOT/'training_kaggle/datasets/tool-distillation-v1'/filename
        rows=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
        by_task=collections.Counter(r.get('task') for r in rows)
        counts[split]={'total_counted':len(rows),'per_profile_counted':{aid:by_task[aid] for aid in IDEAS},
                       'synthetic_counted':sum(r.get('synthetic') is True for r in rows)}
        corpus_checks[split]={'sha256':sha(path),'expected_sha256':manifest['data_sha256'][split],'matches_historical_training_manifest':sha(path)==manifest['data_sha256'][split]}
        source_paths.append(str(path.relative_to(ROOT)).replace('\\','/'))
    historical=read('lab/results/review-v2-20261005/final01/paired-all.json')['results']
    historical=[{k:r.get(k) for k in ('idea','case','profile','status','execution_kind','source_scope',
                                      'agrees_with_specialist','version','split')} for r in historical if r.get('idea') in IDEAS]
    candidates=[]; scan_errors=[]
    for relative in ('model_workflow','training_kaggle','artifacts','lab/results','idp-multitask-20261008-195130'):
        for folder,dirs,files in os.walk(ROOT/relative,onerror=lambda ex:scan_errors.append(str(ex))):
            dirs[:]=[d for d in dirs if d not in ('.git','__pycache__','node_modules','worktree','upstream',
                                                 'local-tools','artifact-archive','llama.cpp')]
            if 'adapter_model.safetensors' in files:
                p=Path(folder)/'adapter_model.safetensors'
                candidates.append({'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size})
    evidence={'created_at':datetime.now(timezone.utc).isoformat(),'step':0,'profiles':profiles,
        'registry_entries':registry,'historical_multitask_manifest':manifest,
        'historical_multitask_counts':counts,'historical_corpus_hash_checks':corpus_checks,
        'historical_metrics_declared_not_reexecuted':{aid:read('idp-multitask-20261008-195130/test_metrics.json')['per_task'][aid] for aid in IDEAS},
        'historical_paired_rows':historical,'adapter_weights_found':candidates,'scan_errors':scan_errors,
        'scope':'Local files only; skipped software/vendor worktrees and archived copies. Absence is not universal proof.',
        'network_calls':0,'model_generations':0,'installations':0,'existing_files_modified':0,
        'source_sha256':{p:sha(ROOT/p) for p in source_paths if (ROOT/p).is_file()}}
    (out/'evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    report='''# Étape 0 — État existant de 1.01 et 1.04

[FAIT] Audit local uniquement. Aucun dataset public téléchargé ou évalué, aucun appel réseau ou LLM, aucun entraînement, aucune installation, aucun fichier existant modifié. Les scripts des anciens diagnostics n'ont pas été relancés. Le fichier evidence.json contient les sources, empreintes et comptes réellement effectués.

| Dimension | 1.01 | 1.04 |
| --- | --- | --- |
| Profil configuré | Llama 3.1 8B, consigne spécialisée | Llama 3.1 8B, consigne spécialisée |
| Calcul actuel | Signatures regex ; unknown si aucune ou plusieurs familles | Pass/fail mixtes à test, commit, environnement, artefact, seed et ordre identiques |
| Adaptateur dédié pour la nouvelle tâche | Non identifié dans les chemins inventoriés | Non identifié dans les chemins inventoriés |
| Adaptateur historique commun | Qwen3 multitâche, distillation synthétique | Le même adaptateur commun |
| Diagnostics archivés | Présents, exemples fictifs | Présents, exemples fictifs |
| Évaluation publique indépendante de la nouvelle tâche | Non identifiée | Non identifiée |
| Intégration existante | Calcul spécialisé + profil Llama consultatif | Calcul spécialisé + profil Llama consultatif |

## Profils réellement résolus par le code

'''
    for aid,p in profiles.items():
        report+=f"[FAIT] {aid} : alias `{p['alias']}`, base `{p['base']}`, version `{p['profile_version']}`. Le code annonce une personnalisation par consigne sans fine-tuning Llama. Aucun contrôle du processus serveur actuellement chargé ni des tags installés n'a été effectué dans cet audit.\n\n"
    report+='''## Adaptateur et diagnostics historiques

[FAIT] `idp-multitask-20261008-195130/adapter/adapter_model.safetensors` est présent. Son manifeste décrit Qwen/Qwen3-4B-Instruct-2507, révision demandée et résolue cdbee75f17c01a7cc42f958dc650907174af0554, un T4, deux époques, tool_distillation=true, expert_validated=false. Ce sont des artefacts historiques inspectés, pas un entraînement réexécuté ici.

'''
    for split,c in counts.items():
        report+=f"[FAIT] Corpus historique {split}, lignes comptées : {c['total_counted']} au total ; 1.01 : {c['per_profile_counted']['1.01']} ; 1.04 : {c['per_profile_counted']['1.04']}. Lignes synthetic=true : {c['synthetic_counted']}. Correspondance SHA256 avec le manifeste d'entraînement : {corpus_checks[split]['matches_historical_training_manifest']}.\n\n"
    report+='''[FAIT] Anomalie de traçabilité : les trois fichiers de corpus actuels ont des SHA256 différents des empreintes du manifeste historique. Les comptes ci-dessus décrivent les fichiers actuels uniquement ; leur identité avec les données réellement utilisées pour entraîner cet adaptateur n'est pas établie. Les empreintes attendues et observées figurent dans evidence.json. Aucun fichier historique n'a été corrigé.

[INCONNU] La cause de cette différence et le nombre exact d'exemples par profil effectivement consommés par l'entraînement historique ne sont pas établis par cet audit.

[FAIT] Le fichier test_metrics.json historique déclare 4/4 JSON valides, décisions et références exactes pour chacune des deux idées. Ces scores déclarés ne sont pas recalculés ; le manifeste décrit une distillation synthétique et ces scores ne prouvent pas la généralisation aux tâches demandées. Les documents historiques signalent des gabarits apparentés entre partitions. Ce corpus est exclu du futur corpus public fiable.

[FAIT] Le fichier paired-all.json contient deux sorties archivées par idée, sur un cas nominal fictif et deux versions de profil. Pour 1.01, une sortie est protocol_valid et l'autre semantic_issue ; pour 1.04, protocol_valid et review_required. Cela illustre notamment qu'un accord avec l'outil ne suffit pas à valider l'explication.

[FAIT] Une campagne de quinze pilotes synthétiques a été préparée. Le statut Kaggle archivé du 12 octobre indique ERROR pour ce kernel. Les registres de campagne publique marquent 1.01 et 1.04 blocked, training_executed=false, corpus non admis. Une préparation ou soumission n'est pas comptée comme un adaptateur dédié entraîné avec succès.

[INCONNU] L'existence d'autres adaptateurs ou évaluations hors des chemins locaux inspectés n'est pas établie. La validité sémantique des diagnostics archivés n'a pas été revue humainement pendant cette étape.

## Client LLM et contrat actuel

[FAIT] `model_workflow/server.py` appelle `model_workflow.review_v21.propose` en mode personnalisé après le calcul spécialisé. Cette fonction utilise `lab.llm.OllamaClient`, un transport requests vers http://127.0.0.1:11434 par défaut, proxies d'environnement désactivés, délai configurable, streaming désactivé et format JSON contraint par schéma. Paramètres usuels : temperature=0, seed=42, num_ctx=4096, num_predict=320. Les alias des profils sélectionnent actuellement Llama, pas les futurs adaptateurs Qwen 1.01/1.04.

[FAIT] Le contrat historique comporte decision, evidence_id, reason, next_check et claims. La réponse subit une validation JSON/schema puis les contrôles de revue. Il ne contient ni decisive_excerpt_span ni flaky_category.

[FAIT] `explainer_core.llm_client.LLMClient` et FakeLLMClient existent. `explainer_core.app_client.AppLLMClient` réutilise le transport Ollama, mais accepte actuellement seulement 3.06 et 4.09. Il n'est donc pas un branchement déjà prêt pour 1.01/1.04. Toute adaptation future devra être proposée par diff et validée.

## Écart avec les objectifs autorisés

[INTERPRÉTATION] 1.01 nécessite une tâche d'extraction sourcée, avec famille seulement si des labels indépendants existent. Les signatures internes ne sont ni des annotations humaines ni un benchmark de spans.

[INTERPRÉTATION] 1.04 doit distinguer constat d'instabilité et classification des causes de flakiness. Les décisions suspected_flaky / insufficient_controls / no_mixed_outcomes ne sont pas des catégories de cause. Aucune substitution de labels n'est justifiée.

[INCONNU] Les licences des données, labels réellement disponibles et volumes exploitables des corpus demandés n'ont pas encore été vérifiés. Le seuil de 200 train par profil n'est pas établi. Ces vérifications appartiennent à l'étape 1.

[INTERPRÉTATION] À clarifier avant l'évaluation : les étapes 3/4 évoquent le test avant l'étape 7 « une fois ». Pour conserver une comparaison indépendante, les choix intermédiaires devraient s'appuyer uniquement sur val, puis les trois conditions figées être comparées sur test dans une campagne finale unique. Aucune règle n'est modifiée à cette étape.

## Reproduction et point d'arrêt

```powershell
python -m training_kaggle.audit_profiles_101_104_step0 --out artifacts/finetuning-101-104-step0-reproduction
```

[FAIT] Le dossier de sortie doit être nouveau ; aucun écrasement. Python et les dépendances déjà présentes de l'application ont été utilisés. Aucune commande d'installation n'a été exécutée.

[FAIT] Fichiers créés : ce rapport, evidence.json, manifest.json, et le script d'audit additif. Arrêt après l'étape 0. L'étape 1 attend la validation utilisateur. Statut des deux futurs modèles : prototype.
'''
    (out/'rapport-etape0.md').write_text(report,encoding='utf-8')
    hashes={name:sha(out/name) for name in ('evidence.json','rapport-etape0.md')}
    hashes['script_audit']=sha(Path(__file__))
    (out/'manifest.json').write_text(json.dumps({'step':0,'sha256':hashes},indent=2),encoding='utf-8')
    print(json.dumps({'output':str(out),'profiles':profiles,'historical_counts':counts,
                      'historical_hashes_match':all(x['matches_historical_training_manifest'] for x in corpus_checks.values()),
                      'adapter_files_found':len(candidates),'scan_errors':scan_errors,'next_step_requires_validation':True},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True)
    audit(parser.parse_args().out)
