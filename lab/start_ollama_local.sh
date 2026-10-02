#!/usr/bin/env bash
# Per-process settings only. Reuse installed models; never pull or expose publicly.
set -eu
cd "$(dirname "$0")/.."
mkdir -p lab/results/ollama-inspection
if curl --max-time 2 -fsS http://127.0.0.1:11434/api/version >/dev/null 2>&1; then
  printf 'Existing loopback server reused\n'
  exit 0
fi
test -d /home/chams/.ollama/models/manifests
nohup env OLLAMA_HOST=127.0.0.1:11434 OLLAMA_MODELS=/home/chams/.ollama/models OLLAMA_NUM_PARALLEL=1 OLLAMA_MAX_LOADED_MODELS=1 ollama serve >lab/results/ollama-inspection/server.log 2>&1 </dev/null &
printf '%s\n' "$!" >lab/results/ollama-inspection/server.pid
for attempt in $(seq 1 30); do
  if curl --max-time 1 -fsS http://127.0.0.1:11434/api/version; then exit 0; fi
  sleep 1
done
exit 1
