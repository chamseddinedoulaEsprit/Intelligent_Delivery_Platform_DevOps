#!/bin/sh
set -eu
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
test -f training_kaggle/results/profile403-gguf-completed-v1-20261012/DOWNLOAD_VERIFIED.json
.venv-wsl/bin/python -m model_workflow.install_profile_403 --export training_kaggle/results/profile403-gguf-completed-v1-20261012/ollama-profile403-nab-v1-q4km
