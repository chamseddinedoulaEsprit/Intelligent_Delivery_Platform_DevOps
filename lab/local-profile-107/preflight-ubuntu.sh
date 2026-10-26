#!/bin/sh
set -eu
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
command -v python3
python3 -c 'import jsonschema, requests; print("dependencies_ok")'
ollama list
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -x .venv-wsl/bin/python ]; then
    .venv-wsl/bin/python -c 'import jsonschema, requests, transformers, jinja2; print("application_venv_ok")'
fi
ps -eo pid,args | grep '[m]odel_workflow.server' || true
.venv-wsl/bin/python - <<'PY'
import json
from importlib.metadata import version
from pathlib import Path
from transformers import AutoTokenizer
from model_workflow.profile_107 import SYSTEM

tokenizer = AutoTokenizer.from_pretrained('training_kaggle/local-tools/qwen3-tokenizer-cdbee75', local_files_only=True)
tokens = tokenizer.apply_chat_template([
    {'role': 'system', 'content': SYSTEM},
    {'role': 'user', 'content': '{"task":"1.07","query_text":"Contrôle technique manuel hors corpus","documents":[]}'}
], tokenize=True, add_generation_prompt=True)
result = {'packages': {name: version(name) for name in ('transformers', 'tokenizers', 'huggingface-hub', 'jinja2', 'jsonschema')},
          'manual_prompt_tokens': len(tokens), 'model_loaded': False, 'generation_executed': False}
assert len(tokens) + 512 <= 2048
Path('lab/local-profile-107/ubuntu-preflight-20261012.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result))
PY
