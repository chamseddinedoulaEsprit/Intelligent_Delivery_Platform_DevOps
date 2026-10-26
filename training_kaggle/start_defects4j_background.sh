#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
IDP_ROOT="$PWD"
IDP_TOOLS="$IDP_ROOT/training_kaggle/local-tools"
if pgrep -f '[b]ash .*/init_defects4j.sh' >/dev/null; then
  echo 'Initialization already running'; exit 0
fi
nohup bash "$IDP_ROOT/training_kaggle/init_defects4j.sh" \
  > "$IDP_TOOLS/init-launcher.log" 2>&1 < /dev/null &
echo "$!" > "$IDP_TOOLS/init.pid"
nohup bash "$IDP_ROOT/training_kaggle/run_defects4j_after_init.sh" \
  > "$IDP_TOOLS/reproduction-launcher.log" 2>&1 < /dev/null &
echo "$!" > "$IDP_TOOLS/reproduction.pid"
echo 'Initialization and reproduction queue started in background'
