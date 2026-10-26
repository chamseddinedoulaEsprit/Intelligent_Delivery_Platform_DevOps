#!/usr/bin/env bash
# Queue reproductions only after successful official initialization.
set -euo pipefail
cd "$(dirname "$0")/.."
IDP_ROOT="$PWD"
IDP_TOOLS="$IDP_ROOT/training_kaggle/local-tools"
IDP_OUT="$IDP_ROOT/training_kaggle/datasets/${1:-defects4j-reproduction-v1}"
mkdir -p "$IDP_OUT"
exec > >(tee -a "$IDP_OUT/run.log") 2>&1
IDP_COMPLETE=false
printf '{"state":"running","complete":false}\n' > "$IDP_OUT/run-status.json"
trap 'code=$?; printf "{\"exit_code\":%s,\"complete\":%s}\n" "$code" "$IDP_COMPLETE" > "$IDP_OUT/run-status.json"' EXIT
printf 'Waiting for successful Defects4J initialization: %s\n' "$(date -u +%FT%TZ)"
for attempt in $(seq 1 900); do
  if [ -f "$IDP_TOOLS/defects4j-init-status.json" ]; then
    if python3 -c 'import json,sys; p=json.load(open(sys.argv[1])); sys.exit(0 if p.get("complete") is True and p.get("exit_code")==0 else 1)' "$IDP_TOOLS/defects4j-init-status.json"; then break; fi
    python3 -c 'import json,sys; p=json.load(open(sys.argv[1])); sys.exit(p.get("exit_code",0))' "$IDP_TOOLS/defects4j-init-status.json"
  fi
  if [ "$attempt" -eq 900 ]; then echo 'Initialization wait expired'; exit 124; fi
  sleep 20
done
export PERL5LIB="$IDP_TOOLS/perl5/lib/perl5${PERL5LIB:+:$PERL5LIB}"
export PATH="$IDP_TOOLS/unzip-package/root/usr/bin:$PATH"
export PATH="$IDP_TOOLS/subversion/root/usr/bin:$PATH"
export LD_LIBRARY_PATH="$IDP_TOOLS/subversion/root/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
IDP_REVIEW="$IDP_ROOT/training_kaggle/datasets/defects4j-review-v1/review_packets.jsonl"
python3 -c 'import json,sys; rows=[json.loads(x) for x in open(sys.argv[1])]; row=next(r for r in rows if r["sample_id"]=="defects4j-Lang-1"); open(sys.argv[2],"w").write(json.dumps(row)+"\n")' "$IDP_REVIEW" "$IDP_OUT/first-case.jsonl"
python3 -m training_kaggle.reproduce_defects4j --review "$IDP_OUT/first-case.jsonl" \
  --out "$IDP_OUT" --defects4j "$IDP_TOOLS/defects4j/framework/bin/defects4j" --java-home "$IDP_TOOLS/jdk11"
python3 -c 'import json,sys; p=json.load(open(sys.argv[1])); assert p["reproduction_status"]=="reproduced", "First case did not reproduce; inspect artifacts before batch"' "$IDP_OUT/artifacts/Lang-1/metadata.json"
python3 -m training_kaggle.reproduce_defects4j --review "$IDP_REVIEW" \
  --out "$IDP_OUT" --defects4j "$IDP_TOOLS/defects4j/framework/bin/defects4j" --java-home "$IDP_TOOLS/jdk11"
python3 -m training_kaggle.enrich_defects4j_candidates --reproductions "$IDP_OUT"
IDP_FINAL="$IDP_OUT/final-evidence-review-$(date -u +%Y%m%d-%H%M%S)"
python3 -m training_kaggle.audit_defects4j_evidence --review "$IDP_REVIEW" \
  --reproductions "$IDP_OUT" --out "$IDP_FINAL" --candidate-filename candidates-enriched.json
python3 -m training_kaggle.draft_defects4j_annotations --source "$IDP_FINAL/review_packets.jsonl" \
  --out "$IDP_FINAL/annotation-drafts"
python3 -m training_kaggle.review_annotation_evidence --drafts "$IDP_FINAL/annotation-drafts/annotation_drafts.jsonl" \
  --official "$IDP_REVIEW" --reproductions "$IDP_OUT" --out "$IDP_FINAL/technical-review"
IDP_COMPLETE=true
