#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
IDP_ROOT="$PWD"
IDP_TOOLS="$IDP_ROOT/training_kaggle/local-tools"
IDP_OUT="$IDP_ROOT/training_kaggle/datasets/defects4j-frozen-test-reproduction-v1"
mkdir -p "$IDP_OUT"
export PERL5LIB="$IDP_TOOLS/perl5/lib/perl5${PERL5LIB:+:$PERL5LIB}"
export PATH="$IDP_TOOLS/subversion/root/usr/bin:$IDP_TOOLS/unzip-package/root/usr/bin:$PATH"
export LD_LIBRARY_PATH="$IDP_TOOLS/subversion/root/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec > >(tee -a "$IDP_OUT/run.log") 2>&1
IDP_COMPLETE=false
trap 'code=$?; printf "{\"exit_code\":%s,\"complete\":%s}\n" "$code" "$IDP_COMPLETE" > "$IDP_OUT/run-status.json"' EXIT
printf 'Frozen test reproduction started: %s\n' "$(date -u +%FT%TZ)"
python3 -m training_kaggle.reproduce_defects4j \
  --review "$IDP_ROOT/training_kaggle/datasets/defects4j-review-v1/frozen-test-execution.jsonl" \
  --out "$IDP_OUT" --defects4j "$IDP_TOOLS/defects4j/framework/bin/defects4j" --java-home "$IDP_TOOLS/jdk11"
IDP_COMPLETE=true
