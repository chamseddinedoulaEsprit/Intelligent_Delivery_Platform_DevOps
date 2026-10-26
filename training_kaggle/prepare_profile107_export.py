"""Package the verified 1.07 adapter for CPU bf16 merge + Q4_K_M export on Kaggle."""
import argparse
import copy
import json
from pathlib import Path
from training_kaggle.profile_campaign import sha

ADAPTER = Path('training_kaggle/results/selected-107-attempt3-diagnosis-20261012/idp-profile-1-07-20261012T111719Z/train/adapter')


def build(out, adapter=ADAPTER):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    original = Path('training_kaggle/kaggle-local-qwen3-base-gguf/conversion.ipynb')
    nb = copy.deepcopy(json.loads(original.read_text(encoding='utf-8')))
    hashes = {n: sha(Path(adapter) / n) for n in ('adapter_config.json', 'adapter_model.safetensors')}
    for cell in nb['cells']:
        if cell['cell_type'] == 'code':
            cell['execution_count'] = None
            cell['outputs'] = []
            source = ''.join(cell['source']).replace('ollama-qwen3-base-q4km-rerun-v5', 'ollama-profile107-gitbugs-v3-q4km')
            source = source.replace('idp-qwen3-base-work-v5', 'idp-profile107-merge-work')
            source = source.replace('qwen3-4b-instruct-2507-bf16-q4_k_m.gguf', 'idp-profile107-gitbugs-v3-q4_k_m.gguf')
            source = source.replace('"adapter_included": False,', '"adapter_included": True, "profile_id": "1.07", "adapter_sha256": EXPECTED_ADAPTER, "supervision": "GitBugs_duplicate_links_templated_explanations", "status": "prototype", "hf_nf4_equivalent": False,')
            cell['source'] = source.splitlines(keepends=True)
    nb['cells'][0]['source'] = ['# Export expérimental du profil 1.07 entraîné sur GitBugs\n',
        'Base HF à révision exacte + adaptateur vérifié, fusion bf16 CPU puis Q4_K_M. Aucun entraînement.\n',
        'Comportement différent de HF NF4 ; aucune validation de précision locale revendiquée.\n']
    nb['cells'][1]['source'] += ('\nEXPECTED_ADAPTER = ' + repr(hashes) + '\n'
        'import gc\n'
        'def verify_sha(path, expected):\n'
        '    h=hashlib.sha256()\n'
        '    with open(path,"rb") as f:\n'
        '        for block in iter(lambda:f.read(8*1024*1024),b""): h.update(block)\n'
        '    if h.hexdigest()!=expected: raise RuntimeError("Adapter hash mismatch: "+str(path))\n'
        'candidates=[p for p in Path("/kaggle/input").rglob("adapter_config.json") if p.parent.name=="adapter" and p.parent.parent.name=="train"]\n'
        'if len(candidates)!=1: raise RuntimeError("Attach the exact completed 1.07 training output; expected one train/adapter")\n'
        'ADAPTER_DIR=candidates[0].parent\n'
        'for name,value in EXPECTED_ADAPTER.items(): verify_sha(ADAPTER_DIR/name,value)\n'
        'if json.loads((ADAPTER_DIR/"adapter_config.json").read_text())["base_model_name_or_path"]!=BASE_MODEL: raise RuntimeError("Adapter base mismatch")\n'
        '(OUT/"adapter-input.json").write_text(json.dumps({"path":str(ADAPTER_DIR),"sha256":EXPECTED_ADAPTER},indent=2))\n'
        ).splitlines(keepends=True)
    # Do not downgrade packages already imported by IPython. Keep merge and
    # conversion in a fresh virtual environment with no inherited site packages.
    build_source = ''.join(nb['cells'][3]['source'])
    build_source = '\n'.join(line for line in build_source.splitlines()
                             if not line.startswith('run_cmd("pip_install"'))
    nb['cells'][3]['source'] = ('''# Isolated CPU-only environment; no in-kernel package replacement.
ENV_DIR = WORK / 'python-env'
run_cmd('create_venv', [sys.executable, '-m', 'venv', '--without-pip', str(ENV_DIR)])
ENV_PYTHON = str(ENV_DIR / 'bin/python')
# Kaggle's ensurepip fails. The host pip installs into the isolated target
# via its documented --python option, without changing notebook packages.
ENV_PIP = [sys.executable, '-m', 'pip', '--python', str(ENV_DIR)]
run_cmd('target_pip_preflight', ENV_PIP + ['--version'])
run_cmd('pip_torch_cpu', ENV_PIP + ['install', '--no-cache-dir',
    '--index-url', 'https://download.pytorch.org/whl/cpu', 'torch==2.11.0'])
run_cmd('pip_merge_convert', ENV_PIP + ['install', '--no-cache-dir',
    'transformers==4.56.2', 'peft==0.17.1', 'accelerate==1.10.1',
    'safetensors==0.6.2', 'huggingface_hub==0.36.2', 'numpy==2.2.6',
    'sentencepiece==0.2.1', 'protobuf==4.25.9', str(repo/'gguf-py')])
preflight = """import json,sys,torch,transformers,peft
from transformers.generation import GenerationMixin
from transformers import AutoModelForCausalLM, AutoTokenizer, Qwen3ForCausalLM
from peft import PeftModel
assert transformers.__version__ == '4.56.2'
assert peft.__version__ == '0.17.1'
assert sys.prefix != sys.base_prefix
print(json.dumps({'python':sys.executable,'prefix':sys.prefix,'torch':torch.__version__,
    'transformers':transformers.__version__,'transformers_file':transformers.__file__,
    'peft':peft.__version__,'imports':'passed'}))
"""
run_cmd('imports_preflight', [ENV_PYTHON, '-I', '-c', preflight])
run_cmd('converter_preflight', [ENV_PYTHON, str(repo/'convert_hf_to_gguf.py'), '--help'])
''' + build_source).splitlines(keepends=True)
    merge_source = '''# Merge only the exact bf16 base; adapter files are verified before download.
from huggingface_hub import snapshot_download, model_info
assert model_info(BASE_MODEL, revision=BASE_REVISION).sha == BASE_REVISION
model_dir = Path(snapshot_download(repo_id=BASE_MODEL, revision=BASE_REVISION,
    local_dir=str(WORK/'base'), allow_patterns=['*.json','*.safetensors','*.txt','*.model','LICENSE*']))
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel
base = AutoModelForCausalLM.from_pretrained(str(model_dir), local_files_only=True,
    torch_dtype=torch.bfloat16, device_map={'': 'cpu'}, low_cpu_mem_usage=True)
assert base.config.architectures == ['Qwen3ForCausalLM']
adapted = PeftModel.from_pretrained(base, str(ADAPTER_DIR), local_files_only=True)
merged = adapted.merge_and_unload(safe_merge=True)
merged_dir = WORK/'merged'
merged.save_pretrained(merged_dir, safe_serialization=True, max_shard_size='2GB')
AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True).save_pretrained(merged_dir)
del base, adapted, merged
gc.collect()
# Remove only this notebook's resolved temporary base snapshot to bound disk use.
assert model_dir.resolve().is_relative_to(WORK.resolve())
shutil.rmtree(model_dir)
model_dir = merged_dir
for name,value in EXPECTED_ADAPTER.items(): verify_sha(ADAPTER_DIR/name,value)
print('Verified adapter merged on CPU into bf16 base; original NF4 evaluation is not equivalent.')
'''
    nb['cells'][4]['source'] = ('''
# Execute merge in a fresh interpreter; imports were tested before any weights.
header = 'import gc,json,shutil,hashlib\\nfrom pathlib import Path\\n'
header += 'BASE_MODEL='+repr(BASE_MODEL)+'\\nBASE_REVISION='+repr(BASE_REVISION)+'\\n'
header += 'WORK=Path('+repr(str(WORK))+')\\nADAPTER_DIR=Path('+repr(str(ADAPTER_DIR))+')\\n'
header += 'EXPECTED_ADAPTER='+repr(EXPECTED_ADAPTER)+'\\n'
header += 'for name,digest in EXPECTED_ADAPTER.items():\\n'
header += '    assert hashlib.sha256((ADAPTER_DIR/name).read_bytes()).hexdigest()==digest, name\\n'
header += 'def verify_sha(path, expected):\\n'
header += '    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==expected, str(path)\\n'
merge_script = WORK/'merge_adapter.py'
merge_script.write_text(header + MERGE_SOURCE, encoding='utf-8')
run_cmd('merge_adapter', [ENV_PYTHON, '-I', str(merge_script)], timeout=7200)
model_dir = WORK/'merged'
assert (model_dir/'config.json').is_file()
'''.replace('MERGE_SOURCE', repr(merge_source))).splitlines(keepends=True)
    convert_source = ''.join(nb['cells'][5]['source'])
    convert_source = convert_source.replace('[sys.executable, str(repo / "convert_hf_to_gguf.py")',
                                            '[ENV_PYTHON, str(repo / "convert_hf_to_gguf.py")')
    # The pinned llama.cpp converter declares 4.57.6; use it only after
    # the PEFT merge process has exited. No interpreter survives this change.
    convert_source = ('''run_cmd('pip_converter_transformers', ENV_PIP + ['install',
    '--no-cache-dir', 'transformers==4.57.6'])
run_cmd('converter_final_preflight', [ENV_PYTHON, str(repo/'convert_hf_to_gguf.py'), '--help'])
''' + convert_source)
    nb['cells'][5]['source'] = convert_source.splitlines(keepends=True)
    for cell in nb['cells']:
        if cell['cell_type'] == 'code':
            compile(''.join(cell['source']), '<107 export>', 'exec')
    (out/'conversion.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=2), encoding='utf-8')
    metadata = {'id': 'chamsdl/idp-profile107-gitbugs-gguf', 'title': 'IDP Profile107 GitBugs GGUF',
        'code_file': 'conversion.ipynb', 'language': 'python', 'kernel_type': 'notebook',
        'is_private': True, 'enable_gpu': False, 'enable_internet': True,
        'dataset_sources': [], 'competition_sources': [], 'kernel_sources': ['chamsdl/idp-profile-1-07-qlora']}
    (out/'kernel-metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    (out/'PREPARATION.json').write_text(json.dumps({'adapter_sha256': hashes,
        'base_revision': 'cdbee75f17c01a7cc42f958dc650907174af0554',
        'notebook_sha256': sha(out/'conversion.ipynb'), 'conversion_executed': False,
        'training_executed': False, 'expert_validated': False}, indent=2), encoding='utf-8')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    print(build(parser.parse_args().out))
