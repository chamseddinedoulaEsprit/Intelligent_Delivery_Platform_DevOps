#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
IDP_ROOT="$PWD"
nohup bash "$IDP_ROOT/training_kaggle/run_defects4j_after_init.sh" defects4j-reproduction-v2 \
  > "$IDP_ROOT/training_kaggle/local-tools/reproduction-v2-launcher.log" 2>&1 < /dev/null &
echo 'Corrected reproduction campaign v2 started; v1 failure retained'
