#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
PYTHON="$ROOT/.venv-wsl/bin/python"

if [[ ! -x "$PYTHON" ]]; then
  echo "Missing executable: $PYTHON" >&2
  echo "Create the WSL virtualenv and install requirements.txt first." >&2
  exit 2
fi

cd "$ROOT"
export IDP_CODE_LOCALIZATION_OLLAMA_MODEL="idp-qwen3-code-localization-base:q4_k_m"
export IDP_OLLAMA_URL="${IDP_OLLAMA_URL:-http://127.0.0.1:11434}"

if ! command -v nvidia-smi >/dev/null 2>&1; then
  echo "NVIDIA GPU is not visible inside WSL (nvidia-smi unavailable); refusing CPU-only launch." >&2
  exit 4
fi
GPU_NAME="$(nvidia-smi --query-gpu=name --format=csv,noheader | head -n 1 | tr -d '\r')"
if [[ -z "$GPU_NAME" ]]; then
  echo "No NVIDIA GPU detected by nvidia-smi; refusing CPU-only launch." >&2
  exit 4
fi

"$PYTHON" -c 'import jsonschema; import model_workflow.server' || {
  echo "The application dependencies are incomplete; install requirements.txt in .venv-wsl." >&2
  exit 2
}
if ! curl -fsS "$IDP_OLLAMA_URL/api/tags" | "$PYTHON" -c 'import json,sys; names=[m["name"] for m in json.load(sys.stdin).get("models",[])]; sys.exit(0 if any(n.split(":")[0]=="idp-qwen3-code-localization-base" for n in names) else 1)'; then
  echo "Ollama is unreachable or the required Qwen tag is missing: $IDP_CODE_LOCALIZATION_OLLAMA_MODEL" >&2
  exit 3
fi

echo "Warming the model with GPU offload requested and verifying Ollama placement..."
curl -fsS "$IDP_OLLAMA_URL/api/generate" \
  -H 'Content-Type: application/json' \
  -d "{\"model\":\"$IDP_CODE_LOCALIZATION_OLLAMA_MODEL\",\"prompt\":\"Réponds uniquement par OK\",\"stream\":false,\"keep_alive\":\"10m\",\"options\":{\"num_gpu\":-1,\"num_predict\":4,\"temperature\":0}}" >/dev/null
if ! curl -fsS "$IDP_OLLAMA_URL/api/ps" | "$PYTHON" -c 'import json,sys; models=json.load(sys.stdin).get("models",[]); sys.exit(0 if any(m.get("size_vram",0)>0 for m in models) else 1)'; then
  echo "Ollama loaded the model without GPU VRAM. Refusing to start the application." >&2
  echo "Check Ollama GPU discovery and verify placement with: ollama ps" >&2
  exit 5
fi

echo "Starting the separate code-localization prototype at http://127.0.0.1:8005"
echo "Detected NVIDIA GPU: $GPU_NAME"
echo "Ollama model: $IDP_CODE_LOCALIZATION_OLLAMA_MODEL"
exec "$PYTHON" -m model_workflow.server --port 8005 "$@"
