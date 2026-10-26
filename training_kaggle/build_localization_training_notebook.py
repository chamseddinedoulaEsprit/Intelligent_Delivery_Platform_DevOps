"""Prepare an unsubmitted notebook; requires an explicitly admitted corpus."""
import argparse
import base64
import json
import zlib
from pathlib import Path


def build(out):
    here=Path(__file__).resolve().parent
    names=['localization_contract.py','train_localization_qlora.py','train_qlora.py','evaluate_frozen_localization.py']
    bundle={name:base64.b64encode((here/name).read_bytes()).decode() for name in names}
    bundle['__init__.py']=''
    packed=base64.b64encode(zlib.compress(json.dumps(bundle).encode())).decode()
    notices={str(p.relative_to(here/'datasets/localization-technical-audit-v3/notices')):base64.b64encode(p.read_bytes()).decode()
        for p in (here/'datasets/localization-technical-audit-v3/notices').rglob('*') if p.is_file()}
    cells=[]
    def add(kind,source):
        c={'id':'cell-'+str(len(cells)),'cell_type':kind,'metadata':{},'source':source.splitlines(keepends=True)}
        if kind=='code':c.update(execution_count=None,outputs=[])
        cells.append(c)
    add('markdown','# Profil 2.03 — QLoRA localisation\nPréparation uniquement. Aucun brouillon admis automatiquement. Définir IDP_REVIEWED_DATA avec le chemin du corpus explicitement approuvé, puis exécuter le précontrôle et le court essai avant la campagne complète. Les notices ne constituent pas une approbation des réponses.\n')
    add('code','import os,sys,json,subprocess,base64,zlib\nfrom pathlib import Path\nos.environ["CUDA_VISIBLE_DEVICES"]="0"\nPACKAGE=Path("/kaggle/working/training_kaggle")\nPACKAGE.mkdir(exist_ok=True)\nbundle=json.loads(zlib.decompress(base64.b64decode('+repr(packed)+')))\nfor name,data in bundle.items(): (PACKAGE/name).write_bytes(base64.b64decode(data))\nnotices=json.loads('+repr(json.dumps(notices))+')\nfor name,data in notices.items():\n    target=Path("/kaggle/working/notices")/name\n    target.parent.mkdir(parents=True,exist_ok=True)\n    target.write_bytes(base64.b64decode(data))\n')
    add('code','requirements=Path("/kaggle/working/requirements-idp.txt")\nrequirements.write_text('+repr((here/'requirements.txt').read_text())+')\nsubprocess.run([sys.executable,"-m","pip","install","-r",str(requirements)],check=True)\n')
    add('code','data=os.environ.get("IDP_REVIEWED_DATA")\nif not data: raise RuntimeError("Corpus non admis : définir IDP_REVIEWED_DATA seulement après revue explicite")\ncommand=[sys.executable,"-m","training_kaggle.train_localization_qlora","--data",data,"--max-length","2048"]\nsubprocess.run(command+["--out","/kaggle/working/localization-preflight","--inspect-only"],cwd="/kaggle/working",check=True)\n')
    add('code','subprocess.run(command+["--out","/kaggle/working/localization-smoke","--smoke-steps","2"],cwd="/kaggle/working",check=True)\n')
    add('code','subprocess.run(command+["--out","/kaggle/working/localization-reviewed-v1"],cwd="/kaggle/working",check=True)\n')
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    (out/'training.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,
        'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':cells},ensure_ascii=False),encoding='utf-8')
    (out/'kernel-metadata.json').write_text(json.dumps({'id':'chamsdl/idp-qwen3-localization-reviewed-v1',
        'title':'IDP Qwen3 Localization Reviewed v1','code_file':'training.ipynb','language':'python',
        'kernel_type':'notebook','is_private':True,'enable_gpu':True,'enable_internet':True,
        'dataset_sources':[],'competition_sources':[],'kernel_sources':[]},indent=2))
    print('Prepared, not submitted:',out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True)
    build(p.parse_args().out)
