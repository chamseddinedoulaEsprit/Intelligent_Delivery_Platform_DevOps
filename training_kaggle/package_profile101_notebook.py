"""Prepare one notebook; never launch Kaggle or copy the sealed test."""
import argparse
import json
import shutil
import zipfile
from pathlib import Path
from training_kaggle.extraction101_eval_common import sha

REQUIREMENTS=['torch==2.8.0','transformers==4.56.2','trl==0.23.1','peft==0.17.1','datasets==4.0.0',
              'accelerate==1.10.1','bitsandbytes==0.47.0','numpy==1.26.4','jsonschema==4.23.0','matplotlib==3.10.6']
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--artifacts',required=True);a=ap.parse_args();p=Path(a.artifacts);out=p/'kaggle-profile101-exploratory'
    out.mkdir(exist_ok=False);bundle=out/'input';bundle.mkdir();d=bundle/'1_01';d.mkdir()
    for name in ('train.jsonl','val.jsonl','manifest.json'):shutil.copyfile(Path('data/1_01')/name,d/name)
    with zipfile.ZipFile(out/'dataset-train-val-only.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
        for f in d.iterdir():z.write(f,'1_01/'+f.name)
    (out/'requirements.txt').write_text('\n'.join(REQUIREMENTS)+'\n',encoding='utf-8')
    common=Path('training_kaggle/extraction101_eval_common.py').read_text(encoding='utf-8');driver=Path('training_kaggle/profile101_exploratory_train.py').read_text(encoding='utf-8')
    def cell(text,kind='code'):return {'cell_type':kind,'metadata':{},'source':text.splitlines(keepends=True),**({'execution_count':None,'outputs':[]} if kind=='code' else {})}
    cells=[cell('''# 1.01 — prototype exploratoire — QLoRA NF4, une T4

[FAIT] Aucun run de ce notebook effectué par l'agent. Révision Qwen figée, seed 42, 3 epochs maximum, smoke 30 steps, perte JSON+EOS seulement, early stopping sur val. Test absent du paquet.

[FAIT] **Blocage actuel : 63 train utilisables sous les budgets figés, moins de 100.** Le notebook s'arrête avant installation/entraînement. Il faut une décision utilisateur explicite sur ce blocage ; ne pas changer le seuil ou le budget automatiquement. Le corpus source reste 112/20/21, intact.

[FAIT] Données CC BY 4.0 ; biais 69/153 passages dans le dernier dixième ; aucune expertise ni résultat démontré. Activer une T4 et Internet uniquement après résolution du blocage. Installer les versions dans un environnement situé dans /kaggle/working, jamais dans le noyau.
''','markdown'),cell('''# Gate: the user's <100 usable-train stopping rule remains in force.
KNOWN_USABLE_TRAIN = 63
MIN_USABLE_TRAIN = 100
if KNOWN_USABLE_TRAIN < MIN_USABLE_TRAIN:
    raise RuntimeError("STOP BEFORE INSTALLATION: 63 usable train (<100). User decision required; no automatic threshold or prompt change.")
'''),cell('''import os,sys,subprocess,json
from pathlib import Path
WORK=Path('/kaggle/working/profile101-environment')
WORK.mkdir(exist_ok=False)
ENV=WORK/'venv'
# without-pip avoids ensurepip failures in Kaggle Python images.
subprocess.run([sys.executable,'-m','venv','--without-pip',str(ENV)],check=True)
PY=ENV/'bin/python'
'''+f'PACKAGES={REQUIREMENTS!r}\n'+'''command=[sys.executable,'-m','pip','--python',str(PY),'install','--no-cache-dir',*PACKAGES]
print('Exact install command:',command)
with (WORK/'install.log').open('w') as log:
    result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
if result.returncode: raise RuntimeError('Installation failed; preserve install.log')
'''),cell(f"(WORK/'frozen_eval_common.py').write_text({common!r},encoding='utf-8')\n(WORK/'train.py').write_text({driver!r},encoding='utf-8')\n"),cell('''# One process, sequential smoke then fresh-base complete run. No test evaluation.
env={**os.environ,'CUDA_VISIBLE_DEVICES':'0','TOKENIZERS_PARALLELISM':'false'}
with (WORK/'training.log').open('w') as log:
    process=subprocess.Popen([str(PY),'-u',str(WORK/'train.py')],cwd=WORK,env=env,
                             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    for line in process.stdout:
        print(line,end='');log.write(line);log.flush()
    code=process.wait()
(WORK/'process-result.json').write_text(json.dumps({'returncode':code,'expert_validated':False}))
if code:raise RuntimeError('Stopped; preserve training.log, length-audit.json, BLOCKED.json and partial artifacts')
''')]
    nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':cells}
    (out/'profile101.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=2),encoding='utf-8')
    readme='''# Kaggle 1.01 — préparation, non exécutée

[FAIT] Blocage avant lancement : 63 train exploitables avec prompt≤7680 et sortie JSON complète≤512, sous le seuil d'arrêt 100. Le notebook s'arrête dans sa première cellule ; aucun paquet installé. Ne pas lever ce contrôle sans décision explicite utilisateur. Si un seuil ou budget est revu, documenter un addendum et conserver les fichiers figés.

[FAIT] Après résolution explicite du blocage :

1. Créer un Dataset Kaggle privé depuis dataset-train-val-only.zip (le dossier 1_01 contient train.jsonl, val.jsonl, manifest.json). Ne jamais uploader test.jsonl pour ce notebook.
2. Importer profile101.ipynb et attacher ce Dataset. Choisir GPU T4, Internet activé. CUDA_VISIBLE_DEVICES=0 limite le processus à une T4, même si deux sont proposées.
3. Examiner la commande exacte d'installation dans le notebook. L'installation est isolée dans /kaggle/working/profile101-environment/venv ; aucune installation locale effectuée.
4. Run All : vérification des hashes, versions, budget complet et perte masquée ; smoke 30 steps, sauvegarde ; rechargement d'une base neuve ; run 3 epochs maximum avec early stopping sur val. Un échec interdit de continuer silencieusement.
5. Rapatrier training.log, install.log, process-result.json et dossier idp101-* complet : run-manifest.json, length-audit.json, BLOCKED.json si présent, smoke/full loss-history.json et courbes, metrics.json, full/adapter, tokenizer, validation-raw.json et SHA256.json.

[INCONNU] Le smoke, mémoire, durée et compatibilité runtime Kaggle ne sont pas encore testés. La validation locale Ollama Q4_K_M et l'entraînement HF NF4 sont différents ; aucun gain présumé. Ce paquet n'est pas un résultat de fine-tuning.

[FAIT] Commande d'installation exacte (générée dans le notebook, pas exécutée ici) :

```text
python -m pip --python /kaggle/working/profile101-environment/venv/bin/python install --no-cache-dir '''+' '.join(REQUIREMENTS)+'''
```
'''
    (out/'README.md').write_text(readme,encoding='utf-8')
    hashes={str(f.relative_to(out)):sha(f) for f in out.rglob('*') if f.is_file()}
    (out/'SHA256.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8');print(str(out))

if __name__=='__main__':main()
