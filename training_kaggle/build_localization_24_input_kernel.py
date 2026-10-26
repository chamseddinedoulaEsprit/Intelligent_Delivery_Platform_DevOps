"""Create a private CPU Kaggle kernel that checks out buggy source and builds inputs only."""
from __future__ import annotations

import hashlib
import json
import ast
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "kaggle-localization-24-input-builder-v1"
QUEUE = HERE / "datasets/defects4j-new-holdout-reproduction-v1/reproduction_queue.jsonl"
ROOTS_AUDIT = HERE / "LOCALIZATION_24_SOURCE_ROOTS_AUDIT_20261010.json"
ARTIFACTS = HERE / "results/defects4j-new-holdout-repro-v1-completed/evidence/reproduction-v1/artifacts"
CONSTRUCTOR = HERE / "construct_localization_24_inputs.py"
PROMPT_MODULE = HERE / "evaluate_localization_hf_conditions.py"
KERNEL_ID = "chamsdl/idp-localization-24-input-builder-v1"
D4J_REV = "8c16da8230843cdc918eaf4ddb449637f02b83c6"
JDK_SHA256 = "5c3f68887c325d36d852ba534303e1f5f1f5cae7d6cc1e951d73e0d8e98a058d"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


queue_rows = [json.loads(x) for x in QUEUE.read_text(encoding="utf-8").splitlines() if x.strip()]
assert len(queue_rows) == 24
roots_audit = json.loads(ROOTS_AUDIT.read_text(encoding="utf-8"))
roots_audit_text = ROOTS_AUDIT.read_text(encoding="utf-8")
assert roots_audit["defects4j_revision"] == D4J_REV
source_roots = roots_audit["source_roots"]
assert set(source_roots) == {row["sample_id"] for row in queue_rows}
roots_audit_sha = digest(ROOTS_AUDIT.read_bytes())
trace_data = {}
for row in queue_rows:
    incident = row["sample_id"]
    trace_path = ARTIFACTS / incident / "stack_trace.txt"
    assert trace_path.is_file(), incident
    trace_data[incident] = trace_path.read_text(encoding="utf-8", errors="replace")
queue_text = QUEUE.read_text(encoding="utf-8")
constructor_text = CONSTRUCTOR.read_text(encoding="utf-8")
prompt_text = PROMPT_MODULE.read_text(encoding="utf-8")
import ast
tree = ast.parse(prompt_text)
system_b = None
for node in tree.body:
    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SYSTEM_B" for t in node.targets):
        system_b = ast.literal_eval(node.value)
        break
assert system_b and digest(system_b.encode("utf-8")) == "119d19b6daa1b909c75fe8a49bc589d0384f3c303f105e5626663991e867b4e8"

setup_code = f'''# Source checkout and input preparation only. No labels, patches, model weights, or inference.
import hashlib, json, os, pathlib, shutil, subprocess, tarfile, urllib.request
ROOT=pathlib.Path("/kaggle/working/localization-24-inputs")
ROOT.mkdir(parents=True,exist_ok=False)
def run(cmd,log,cwd=None,env=None):
    with open(log,"w",encoding="utf-8",errors="replace") as f:
        p=subprocess.Popen(list(map(str,cmd)),cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        for line in p.stdout:
            print(line,end="",flush=True); f.write(line); f.flush()
        rc=p.wait()
    if rc: raise RuntimeError(f"command failed {{rc}}: {{cmd}}; see {{log}}")
    return rc
run(["apt-get","update"],ROOT/"apt-update.log")
run(["apt-get","install","-y","git","subversion","perl","cpanminus","make","gcc","g++","unzip","libsvn-perl"],ROOT/"apt-install.log")
archive=ROOT/"jdk11.tar.gz"
urllib.request.urlretrieve("https://github.com/adoptium/temurin11-binaries/releases/download/jdk-11.0.32.1%2B1/OpenJDK11U-jdk_x64_linux_hotspot_11.0.32.1_1.tar.gz",archive)
assert hashlib.sha256(archive.read_bytes()).hexdigest()=="{JDK_SHA256}"
jdk_root=ROOT/"jdk11"; jdk_root.mkdir()
with tarfile.open(archive,"r:gz") as tf: tf.extractall(jdk_root,filter="data")
java_homes=list(jdk_root.glob("jdk-11.0.32.1+1")); assert len(java_homes)==1
java_home=java_homes[0]
d4j=ROOT/"defects4j"
run(["git","clone","https://github.com/rjust/defects4j.git",d4j],ROOT/"git-clone.log")
run(["git","checkout","{D4J_REV}"],ROOT/"git-checkout.log",cwd=d4j)
assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=d4j,text=True).strip()=="{D4J_REV}"
run(["cpanm","--installdeps","."],ROOT/"cpanm-install.log",cwd=d4j)
run(["bash","init.sh"],ROOT/"defects4j-init.log",cwd=d4j)
env=dict(os.environ,JAVA_HOME=str(java_home),TZ="America/Los_Angeles")
env["PATH"]=str(java_home/"bin")+os.pathsep+str(d4j/"framework/bin")+os.pathsep+env.get("PATH","")
queue_text={queue_text!r}
(ROOT/"reproduction_queue.jsonl").write_text(queue_text,encoding="utf-8")
rows=[json.loads(x) for x in queue_text.splitlines() if x.strip()]
worktrees=ROOT/"worktrees"; worktrees.mkdir()
source_roots={source_roots!r}
(ROOT/"source_roots_audit.json").write_text({roots_audit_text!r},encoding="utf-8")
(ROOT/"source_roots.json").write_text(json.dumps(source_roots,indent=2),encoding="utf-8")
progress={{"phase":"checkouts","completed":0,"total":24,"cases":[],"disk_free_bytes":shutil.disk_usage(ROOT).free}}
(ROOT/"construction-progress.json").write_text(json.dumps(progress,indent=2),encoding="utf-8")
def prune_to_java_roots(worktree,relative_roots):
    allowed=[(worktree/path).resolve() for path in relative_roots]
    for current,dirs,files in os.walk(worktree,topdown=False):
        current_path=pathlib.Path(current)
        for filename in files:
            path=(current_path/filename).resolve()
            keep=path.suffix==".java" and any(path.is_relative_to(root) for root in allowed)
            if not keep: path.unlink(missing_ok=True)
        for dirname in dirs:
            path=(current_path/dirname).resolve()
            needed=any(path==root or path.is_relative_to(root) or root.is_relative_to(path) for root in allowed)
            if not needed: shutil.rmtree(path,ignore_errors=True)
for i,row in enumerate(rows,1):
    incident=row["sample_id"]; project=row["repository_id"]; bug=row["upstream_record"]["bug.id"]
    dest=worktrees/incident
    print(f"CHECKOUT {{i}}/24 {{incident}}",flush=True)
    d4j_bin=str(d4j/"framework/bin/defects4j")
    run([d4j_bin,"checkout","-p",project,"-v",str(bug)+"b","-w",dest],ROOT/(incident+"-checkout.log"),env=env)
    production=source_roots[incident]["production"]
    tests=source_roots[incident]["tests"]
    assert production, f"No production source root exported for {{incident}}"
    for rel in production+tests:
        resolved=(dest/rel).resolve()
        assert resolved.is_relative_to(dest.resolve()) and resolved.is_dir(), (incident,rel)
    prune_to_java_roots(dest,production+tests)
    for rel in production+tests:
        assert list((dest/rel).rglob("*.java")), (incident,rel,"no Java sources after pruning")
    progress["completed"]=i
    progress["cases"].append({{"incident_id":incident,"status":"checkout_pruned","disk_free_bytes":shutil.disk_usage(ROOT).free}})
    progress["disk_free_bytes"]=shutil.disk_usage(ROOT).free
    (ROOT/"construction-progress.json").write_text(json.dumps(progress,indent=2),encoding="utf-8")
print("CHECKOUTS_COMPLETE",flush=True)
'''

build_code = f'''# Build patch-blind inputs and freeze them. Tokenizer files only; no model weights are loaded.
import json, pathlib, zipfile, traceback
ROOT=pathlib.Path("/kaggle/working/localization-24-inputs")
traces={trace_data!r}
trace_root=ROOT/"traces"; trace_root.mkdir()
for incident,text in traces.items():
    d=trace_root/incident; d.mkdir()
    (d/"stack_trace.txt").write_text(text,encoding="utf-8")
(ROOT/"system_B.txt").write_text({system_b!r},encoding="utf-8")
(ROOT/"construct_localization_24_inputs.py").write_text({constructor_text!r},encoding="utf-8")
import subprocess,sys
cmd=[sys.executable,str(ROOT/"construct_localization_24_inputs.py"),"--queue",str(ROOT/"reproduction_queue.jsonl"),"--traces",str(trace_root),"--worktrees",str(ROOT/"worktrees"),"--source-roots",str(ROOT/"source_roots.json"),"--source-roots-audit",str(ROOT/"source_roots_audit.json"),"--system-prompt",str(ROOT/"system_B.txt"),"--out",str(ROOT/"frozen-inputs")]
try:
    subprocess.run(cmd,check=True)
except BaseException:
    (ROOT/"input-build-error.txt").write_text(traceback.format_exc(),encoding="utf-8")
    raise
bundle=ROOT/"localization-24-inputs-v1.zip"
with zipfile.ZipFile(bundle,"w",compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted((ROOT/"frozen-inputs").glob("*")):
        z.write(p,p.relative_to(ROOT).as_posix())
print("INPUTS_ONLY_BUNDLE",bundle,"bytes",bundle.stat().st_size,flush=True)
'''

OUT.mkdir(parents=True, exist_ok=True)
notebook = {
    "cells": [
        {"cell_type": "markdown", "metadata": {}, "source": [
            "# Defects4J 24-case input construction only\n",
            "\n",
            "Private CPU run. Checks out only buggy source versions, builds prompt inputs under the frozen candidate-selection protocol, measures tokenizer lengths, and exports hashes. It does not open patches/references, load model weights, or evaluate a model.\n"
        ]},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": setup_code.splitlines(keepends=True)},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": build_code.splitlines(keepends=True)},
    ],
    "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                 "language_info": {"name": "python", "version": "3.10.12"}},
    "nbformat": 4, "nbformat_minor": 5,
}
(OUT / "input-build.ipynb").write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8")
(OUT / "kernel-metadata.json").write_text(json.dumps({
    "id": KERNEL_ID, "title": "IDP Localization 24 Input Builder v1",
    "code_file": "input-build.ipynb", "language": "python", "kernel_type": "notebook",
    "is_private": True, "enable_gpu": False, "enable_internet": True,
    "dataset_sources": [], "competition_sources": [], "kernel_sources": []
}, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"kernel_dir": str(OUT), "queue_sha256": digest(queue_text.encode()),
                  "constructor_sha256": digest(constructor_text.encode()),
                  "system_b_sha256": digest(system_b.encode()),
                  "notebook_sha256": digest((OUT/"input-build.ipynb").read_bytes()),
                  "metadata_sha256": digest((OUT/"kernel-metadata.json").read_bytes())}, indent=2))
