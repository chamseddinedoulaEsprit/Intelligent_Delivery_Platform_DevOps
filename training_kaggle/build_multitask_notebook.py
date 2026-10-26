"""Package only generated tool supervision into a private Kaggle notebook."""
import json
import base64
import zlib
from pathlib import Path

HERE=Path(__file__).resolve().parent


def build(data,out,benchmark=False):
    data,out=Path(data),Path(out)
    if out.exists(): raise FileExistsError('Preserve previous submission')
    out.mkdir(parents=True)
    cells=[]
    def add(kind,source):
        cell={'id':f'cell-{len(cells)}','cell_type':kind,'metadata':{},'source':source.splitlines(keepends=True)}
        if kind=='code':cell.update(execution_count=None,outputs=[])
        cells.append(cell)
    add('markdown','# IDP — Qwen3 multitâche : interprétation des outils\n\n16 idées. Données synthétiques et cibles calculées par les outils, pas des annotations humaines. Les partitions partagent des modèles de scénario : aucune généralisation aux incidents réels n’est démontrée. Les calculs spécialisés restent hors LLM. Aucune action automatique.\n')
    requirements=(HERE/'requirements.txt').read_text(encoding='utf-8')
    add('code','import os, sys, subprocess, json\nfrom pathlib import Path\nos.environ["CUDA_VISIBLE_DEVICES"]="0"\nos.environ.pop("HF_TOKEN",None)\nPath("/kaggle/working/requirements-idp.txt").write_text('+repr(requirements)+')\nsubprocess.run([sys.executable,"-m","pip","install","-r","/kaggle/working/requirements-idp.txt"],check=True)\n')
    source=(HERE/'train_qlora.py').read_text(encoding='utf-8')
    bundle={name:(data/(name+'.jsonl')).read_text(encoding='utf-8') for name in ('train','validation','test')}
    packed=base64.b64encode(zlib.compress(json.dumps(bundle,ensure_ascii=False).encode('utf-8'))).decode('ascii')
    add('code','import base64,zlib\nPath("/kaggle/working/train_qlora.py").write_text('+repr(source)+',encoding="utf-8")\nDATA=Path("/kaggle/working/tool-distillation")\nDATA.mkdir(exist_ok=True)\nbundle=json.loads(zlib.decompress(base64.b64decode('+repr(packed)+')).decode("utf-8"))\nfor name,content in bundle.items(): (DATA/(name+".jsonl")).write_text(content,encoding="utf-8")\n')
    add('code','from datetime import datetime,timezone\nOUT="/kaggle/working/idp-multitask-"+datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")\ncommand=[sys.executable,"/kaggle/working/train_qlora.py","--data",str(DATA),"--out",OUT,"--tool-distillation","--max-length","1536","--rank","8","--epochs","2","--revision","cdbee75f17c01a7cc42f958dc650907174af0554"]\nsubprocess.run(command+["--inspect-only"],check=True)\n')
    add('code','log=Path("/kaggle/working/training.log")\nwith log.open("w",encoding="utf-8") as handle:\n    process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)\n    for line in process.stdout:\n        handle.write(line);handle.flush();print(line,end="",flush=True)\n    code=process.wait()\nPath("/kaggle/working/process_result.json").write_text(json.dumps({"returncode":code,"expert_validated":False,"scope":"synthetic_tool_distillation"}))\nif code: raise RuntimeError("Training failed; see training.log and process_result.json, returncode="+str(code))\n')
    add('code','import shutil\nprint(Path(OUT,"test_metrics.json").read_text())\nprint(shutil.make_archive(OUT,"zip",OUT))\n')
    if benchmark:
        cells[0]['source']=['# Qwen3 — RCAEval RE2-SS\nLabels officiels de service responsable. Télémétries mesurées pendant des pannes injectées. Deux tâches liées par incident ; familles service/panne disjointes entre partitions. Explications prudentes par gabarit, pas de diagnostics humains annotés.\n']
        for cell in cells:
            if cell['cell_type']=='code' and 'command=[' in ''.join(cell['source']):
                cell['source']=''.join(cell['source']).replace('--tool-distillation','--benchmark').replace('synthetic_tool_distillation','rcaeval_benchmark').splitlines(keepends=True)
            if cell['cell_type']=='code' and 'process_result.json' in ''.join(cell['source']):
                cell['source']=''.join(cell['source']).replace('synthetic_tool_distillation','rcaeval_benchmark').splitlines(keepends=True)
    notebook={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':cells}
    (out/'multitask.ipynb').write_text(json.dumps(notebook,ensure_ascii=False,indent=1),encoding='utf-8')
    metadata={'id':'chamsdl/idp-qwen3-multitask-tool-review','title':'IDP Qwen3 Multitask Tool Review',
        'code_file':'multitask.ipynb','language':'python','kernel_type':'notebook','is_private':True,
        'enable_gpu':True,'enable_internet':True,'dataset_sources':[],'competition_sources':[],'kernel_sources':[]}
    if benchmark:
        metadata.update(id='chamsdl/idp-qwen3-rcaeval',title='IDP Qwen3 RCAEval')
    (out/'kernel-metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    (out/'corpus_manifest.json').write_bytes((data/'corpus_manifest.json').read_bytes())


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',required=True);parser.add_argument('--out',required=True)
    parser.add_argument('--benchmark',action='store_true')
    args=parser.parse_args();build(args.data,args.out,args.benchmark)
