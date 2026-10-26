"""Snapshot only of ongoing exploration; never claims a complete evaluation."""
import argparse
import collections
import json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
from training_kaggle.extraction101_eval_common import sha

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--artifacts',required=True);a=ap.parse_args()
    p=Path(a.artifacts);timestamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=p/'status-snapshots'/timestamp;out.mkdir(parents=True,exist_ok=False)
    results={}
    for m in ('llama','qwen'):
        rows=[json.loads(f.read_text(encoding='utf-8')) for f in (p/'model-generations'/m).glob('*.json')]
        latency=[sum(v.get('wall_seconds',0) for v in r['attempts']) for r in rows if r['attempts']]
        results[m]={'records_saved':len(rows),'required':132,'counts':dict(collections.Counter(r['status'] for r in rows)),
                    'latency_current_sample_median_s':float(np.median(latency)) if latency else None,
                    'evaluation_complete':len(rows)==132}
    baseline=json.loads((p/'baselines/results.json').read_text(encoding='utf-8'))
    snapshots={'timestamp_utc':timestamp,'status':'exploratory_never_demonstrated','model_status':'prototype',
               'step3':'completed','step4':'incomplete','models':results,'test_opened':False,
               'fine_tuning_headroom':'unknown: comparison incomplete','kaggle_notebook_prepared':False}
    (out/'status.json').write_text(json.dumps(snapshots,indent=2),encoding='utf-8')
    report='''# Point d'étape — exploration 1.01

[FAIT] Étape 3 terminée ; étape 4 incomplète. Le registre additif consigne exploratoire/prototype, 112 train/20 val/21 test, et 69/153 passages dans le dernier dixième. Aucun résultat ne sera qualifié de démontré. Aucun entraînement LLM, aucune installation, aucun notebook Kaggle.

[FAIT] Les baselines ont été exécutées sur validation et cinq plis par projet. Les 21 cas test restent fermés. Le bootstrap est par projet, 10 000 tirages ; ses intervalles restent exploratoires. Le N de queue choisi sur val est 30 ; les choix des plis extérieurs sont faits sur leurs projets intérieurs, jamais sur le test.

| Baseline | Exact val | F1 caractères val | F1 caractères CV [IC 95 % projet] |
| --- | ---: | ---: | --- |
'''
    for m in ('first_error_line','tail_N_selected_on_val','tfidf_logistic_lines','oracle_line_envelope'):
        v=baseline['results']['val'][m];cvname='tail_N_selected_inner_projects' if m=='tail_N_selected_on_val' else m
        c=baseline['results']['cv_oof'][cvname];ci=c['char_f1']['project_bootstrap_95']
        report+=f"| {m} | {v['exact_span']['mean']:.3f} | {v['char_f1']['mean']:.3f} | {c['char_f1']['mean']:.3f} [{ci[0]:.3f}, {ci[1]:.3f}] |\n"
    report+='''
[FAIT] La baseline queue choisie sur val a une estimation val optimiste. Les règles actuelles classify ne produisent pas de span : extraction non applicable, sans modification de l'application. Le plafond oracle n'est pas une performance de modèle.

[FAIT] Les longueurs de chaque entrée sont dans token-lengths-v2.csv. Llama : 1 888–14 657 tokens de prompt ; Qwen : 2 168–12 349. Budget commun prompt+512≤8192 : 91/132 cas admissibles aux deux modèles, dont 18 val et 73 train. Les 41 autres restent non évaluables, sans nouvelle troncature. Les 132 logs avaient déjà été tronqués à la construction.

[FAIT] Contrôles de tokenisation hors cohorte réussis après une correction technique BOS Llama consignée et sans changement du système. Les métadonnées des GGUF servent au comptage ; Qwen concorde aussi avec son tokenizer officiel épinglé. Les modèles demandés sont tous deux installés en Q4_K_M et identifiés par digest. La révision HF exacte Llama demeure inconnue ; Qwen concorde avec l'artefact converti de cdbee75f17c01a7cc42f958dc650907174af0554.

'''
    for m,r in results.items():
        report+=f"[FAIT] {m} : {r['records_saved']}/132 dossiers sauvegardés à cet instant. Statuts : {json.dumps(r['counts'])}. Ces comptes ne sont pas un score final ni une cohorte comparable complète.\n\n"
    report+='''[FAIT] L'envoi Llama a été interrompu après des erreurs de transport (délais et HTTP 500), sans relance des cas enregistrés. La tentative Qwen se poursuit séparément dans qwen-run.log, avec les paramètres figés. Une reprise ne doit ni écraser ni régénérer les dossiers déjà enregistrés. Les erreurs restent des échecs comptabilisés.

[FAIT] GPU mesuré : RTX 3050 Laptop, 4 Go VRAM ; RAM Windows 15,19 Gio, distincte de la limite WSL. Les latences déjà mesurées sont archivées par requête mais ne valent pas une estimation finale. Ollama a rapporté 6,15 Go chargés/2,23 Go VRAM pour Llama, et 3,82 Go chargés/2,29 Go VRAM pour Qwen lors des contrôles ; ce ne sont pas des pics mémoire.

[INTERPRÉTATION] À contexte 8192, poids+KV float16+surcoût de 0,5–1,5 Gio : mémoire totale estimée Llama 6,08–7,08 Gio ; Qwen 3,95–4,95 Gio. Cette estimation ne promet pas une résidence GPU complète et n'est pas un profilage de pic.

[INCONNU] Marge du fine-tuning, meilleur modèle ou équivalence : comparaison incomplète. Aucune sélection, aucune promesse d'amélioration, aucun notebook préparé. Les dépassements de contexte ne sont pas résolus par le fine-tuning.

```powershell
python -m unittest discover -s tests_extraction101 -v
python -m training_kaggle.evaluate_extraction101_baselines --data data/1_01 --out artifacts/extraction101-baselines-reproduction
python -m training_kaggle.status_extraction101_exploratory --artifacts artifacts/finetuning-101-exploratory-step3-4-20261013
```

[FAIT] La troisième commande produit un nouvel instantané sans génération ni test. Les sept tests unittest ont passé. Les fichiers nouveaux incluent scripts, protocole, registre, baselines et régression logistique figée, longueurs, sorties brutes et instantanés ; aucun ancien fichier de l'application modifié.
'''
    (out/'rapport-partiel.md').write_text(report,encoding='utf-8')
    hashes={str(f):sha(f) for f in sorted(p.rglob('*')) if f.is_file() and f.suffix not in ('.log','.pyc') and 'status-snapshots' not in f.parts}
    for f in sorted(Path('training_kaggle').glob('*extraction101*.py')):hashes[str(f)]=sha(f)
    hashes['training_kaggle/extraction101_eval_common.py']=sha('training_kaggle/extraction101_eval_common.py')
    hashes[str(out/'rapport-partiel.md')]=sha(out/'rapport-partiel.md');hashes[str(out/'status.json')]=sha(out/'status.json')
    (out/'manifest-snapshot.json').write_text(json.dumps({'timestamp_utc':timestamp,'warning':'Live run may add files after this snapshot.','sha256':hashes},indent=2),encoding='utf-8')
    print(json.dumps({'snapshot':str(out),**snapshots},indent=2))

if __name__=='__main__':main()
