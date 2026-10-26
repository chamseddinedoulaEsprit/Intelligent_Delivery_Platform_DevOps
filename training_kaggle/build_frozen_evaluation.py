"""Package a private inference-only Kaggle comparison with source notices."""
import base64
import json
import zlib
from pathlib import Path


def build(out, benchmark_path=None, reproduction_path=None, kernel_id=None):
    here = Path(__file__).resolve().parent
    benchmark = Path(benchmark_path) if benchmark_path else here/'datasets/defects4j-frozen-test-evidence-v1'
    freeze = json.loads((benchmark/'freeze_manifest.json').read_text(encoding='utf-8'))
    split = freeze.get('split','test')
    reproductions = Path(reproduction_path) if reproduction_path else here/'datasets/defects4j-frozen-test-reproduction-v1'
    bundle = {p.name:p.read_text(encoding='utf-8') for p in benchmark.iterdir() if p.is_file()}
    bundle['evaluate_frozen_localization.py'] = (here/'evaluate_frozen_localization.py').read_text(encoding='utf-8')
    bundle['resolve_kaggle_adapter.py'] = (here/'resolve_kaggle_adapter.py').read_text(encoding='utf-8')
    bundle['bounded_attention.py'] = (here/'bounded_attention.py').read_text(encoding='utf-8')
    # Preserve licenses, notices and complete originals for every code excerpt.
    for row in map(json.loads, (benchmark/(split+'-inputs.jsonl')).read_text(encoding='utf-8').splitlines()):
        incident = row['incident_id']
        tree = reproductions/'artifacts'/incident/'worktree'
        licenses = [p for p in tree.iterdir() if p.is_file() and p.name.lower().startswith(('license','licence','notice'))]
        if not licenses:
            raise ValueError('Project license missing: '+incident)
        for p in licenses:
            bundle['attribution/'+incident+'/'+p.name] = p.read_text(encoding='utf-8',errors='replace')
        for c in row['tool_outputs']['candidates']:
            p = tree/c['file']
            import hashlib
            if hashlib.sha256(p.read_bytes()).hexdigest() != c['source_sha256']:
                raise ValueError('Source hash mismatch: '+str(p))
            bundle['attribution/'+incident+'/source/'+c['file']] = p.read_text(encoding='utf-8',errors='replace')
    # Frozen hashes describe bytes, including Windows CRLF. Text reads/writes
    # would normalize line endings when moving this bundle to Linux.
    binary_bundle = {name:base64.b64encode(content.encode('utf-8')).decode('ascii')
                     for name,content in bundle.items()}
    for p in benchmark.iterdir():
        if p.is_file():
            binary_bundle[p.name] = base64.b64encode(p.read_bytes()).decode('ascii')
    packed = base64.b64encode(zlib.compress(json.dumps(binary_bundle).encode())).decode()
    cells = []
    def add(kind, source):
        cell = {'id':'cell-'+str(len(cells)), 'cell_type':kind,'metadata':{},'source':source.splitlines(keepends=True)}
        if kind=='code': cell.update(execution_count=None, outputs=[])
        cells.append(cell)
    add('markdown', '# IDP — comparaison figée Defects4J\n18 entrées, 24 cas prévus dont 6 timeouts. Inférence uniquement. Notices et sources originales conservées dans attribution. Aucun entraînement ni validation d’expertise. Les adaptateurs historiques sont comparés sous une consigne commune ; ils n’ont pas été entraînés sur ce schéma.\n')
    add('code', 'import os,sys,subprocess,json,base64,zlib\nfrom pathlib import Path\nos.environ["CUDA_VISIBLE_DEVICES"]="0"\nPath("/kaggle/working/requirements-idp.txt").write_text('+repr((here/'requirements.txt').read_text())+')\nsubprocess.run([sys.executable,"-m","pip","install","-r","/kaggle/working/requirements-idp.txt"],check=True)\n')
    add('code', 'ROOT=Path("/kaggle/working/frozen-benchmark")\nROOT.mkdir(exist_ok=False)\nbundle=json.loads(zlib.decompress(base64.b64decode('+repr(packed)+')))\nfor name,content in bundle.items():\n    p=ROOT/name\n    p.parent.mkdir(parents=True,exist_ok=True)\n    p.write_bytes(base64.b64decode(content))\n')
    add('code', 'sys.path.insert(0,str(ROOT))\nfrom resolve_kaggle_adapter import resolve\nsources={"synthetic":"idp-qwen3-multitask-tool-review","rcaeval":"idp-qwen3-rcaeval"}\ncommand=[sys.executable,str(ROOT/"evaluate_frozen_localization.py"),"--benchmark",str(ROOT),"--out","/kaggle/working/frozen-comparison"]\nfor name,slug in sources.items():\n    adapter=resolve("/kaggle/input",slug)\n    print(name,"adapter:",adapter,flush=True)\n    command += ["--adapter",name+"="+str(adapter)]\nsubprocess.run(command+["--inspect-only"],check=True)\n')
    add('code', 'with Path("/kaggle/working/evaluation.log").open("w",encoding="utf-8") as log:\n    process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)\n    for line in process.stdout:\n        log.write(line);log.flush();print(line,end="",flush=True)\n    code=process.wait()\nPath("/kaggle/working/process_result.json").write_text(json.dumps({"returncode":code,"training_executed":False,"expert_validated":False}))\nif code: raise RuntimeError("Evaluation failed; see evaluation.log")\n')
    out = Path(out)
    out.mkdir(parents=True,exist_ok=False)
    (out/'evaluation.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,
        'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':cells},ensure_ascii=False),encoding='utf-8')
    if split=='validation':
        cells[0]['source']=['# IDP — validation de la consigne v2\nPartition validation uniquement. '+str(freeze['available_inputs'])+' entrées sur '+str(freeze['planned_cases'])+' cas prévus. Résultats test historiques conservés. Inférence uniquement.\n']
    (out/'kernel-metadata.json').write_text(json.dumps({'id':kernel_id or 'chamsdl/idp-qwen3-frozen-comparison-v1',
        'title':'IDP Qwen3 Frozen Comparison v1','code_file':'evaluation.ipynb','language':'python',
        'kernel_type':'notebook','is_private':True,'enable_gpu':True,'enable_internet':True,
        'dataset_sources':[],'competition_sources':[],
        'kernel_sources':['chamsdl/idp-qwen3-multitask-tool-review','chamsdl/idp-qwen3-rcaeval']},indent=2))
    print('Packaged private evaluation:',out)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True)
    parser.add_argument('--benchmark');parser.add_argument('--reproductions');parser.add_argument('--kernel-id')
    args=parser.parse_args()
    build(args.out,args.benchmark,args.reproductions,args.kernel_id)
