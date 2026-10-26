#!/bin/sh
set -eu
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
deadline=$(( $(date +%s) + 3600 ))
while [ ! -f training_kaggle/results/profile107-gguf-completed-v3-20261012/DOWNLOAD_VERIFIED.json ]; do
    if [ "$(date +%s)" -ge "$deadline" ]; then
        echo 'Download not verified within one hour; installation stopped.' >&2
        exit 1
    fi
    sleep 5
done
.venv-wsl/bin/python -c 'from transformers import AutoTokenizer; import jsonschema, requests'
exec sh lab/local-profile-107/install-ubuntu.sh
