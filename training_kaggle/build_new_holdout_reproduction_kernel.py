"""Build a private Kaggle CPU kernel for the reserved Defects4J reproductions."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
QUEUE = HERE / "datasets/defects4j-new-holdout-reproduction-v1/reproduction_queue.jsonl"
SCRIPT = HERE / "reproduce_defects4j.py"
JDK_ARCHIVE = HERE / "local-tools/jdk11.tar.gz"
OUT = HERE / "kaggle-defects4j-new-holdout-repro-v1"
KAGGLE_ID = "chamsdl/idp-defects4j-new-holdout-reproduction-v1"
D4J_REVISION = "8c16da8230843cdc918eaf4ddb449637f02b83c6"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


queue_raw = QUEUE.read_bytes()
queue_sha = hashlib.sha256(queue_raw).hexdigest()
script_sha = sha(SCRIPT)
jdk_sha = sha(JDK_ARCHIVE)
queue_literal = queue_raw.decode("utf-8")
script_literal = SCRIPT.read_text(encoding="utf-8")

setup = f'''# Reserved holdout reproduction only; no model inference/training or patch access.
import hashlib, json, os, pathlib, shutil, subprocess, tarfile, urllib.request

ROOT = pathlib.Path("/kaggle/working/new-holdout-reproduction")
ROOT.mkdir(parents=True, exist_ok=True)
def run_logged(command, log_path, cwd=None, env=None):
    print("RUN:", " ".join(map(str, command)), flush=True)
    with open(log_path, "w", encoding="utf-8", errors="replace") as log:
        p = subprocess.Popen(list(map(str, command)), cwd=cwd, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in p.stdout:
            print(line, end="", flush=True)
            log.write(line); log.flush()
        code = p.wait()
    if code:
        raise RuntimeError(f"Command failed ({{code}}); inspect {{log_path}}")
    return code

queue_bytes = {queue_literal!r}.encode("utf-8")
expected_queue_sha = "{queue_sha}"
assert hashlib.sha256(queue_bytes).hexdigest() == expected_queue_sha
(ROOT / "reproduction_queue.jsonl").write_bytes(queue_bytes)
assert len(queue_bytes.splitlines()) == 24
assert "patch" not in queue_bytes.decode("utf-8").lower()

script = {script_literal!r}
expected_script_sha = "{script_sha}"
assert hashlib.sha256(script.encode("utf-8")).hexdigest() == expected_script_sha
(ROOT / "reproduce_defects4j.py").write_text(script, encoding="utf-8")

run_logged(["apt-get", "update"], ROOT / "apt-update.log")
run_logged(["apt-get", "install", "-y", "git", "subversion", "perl", "cpanminus",
            "make", "gcc", "g++", "unzip", "libsvn-perl"], ROOT / "apt-install.log")

archive_url = "https://github.com/adoptium/temurin11-binaries/releases/download/jdk-11.0.32.1%2B1/OpenJDK11U-jdk_x64_linux_hotspot_11.0.32.1_1.tar.gz"
archive = ROOT / "jdk11.tar.gz"
urllib.request.urlretrieve(archive_url, archive)
expected_jdk_sha = "{jdk_sha}"
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
assert digest == expected_jdk_sha, f"JDK SHA256 mismatch: {{digest}}"
jdk_root = ROOT / "jdk11"
jdk_root.mkdir(exist_ok=True)
with tarfile.open(archive, "r:gz") as tf:
    tf.extractall(jdk_root, filter="data")
java_homes = list(jdk_root.glob("jdk-11.0.32.1+1"))
assert len(java_homes) == 1
JAVA_HOME = java_homes[0]
assert '11.0.32.1' in (JAVA_HOME / "release").read_text()

d4j = ROOT / "defects4j"
run_logged(["git", "clone", "https://github.com/rjust/defects4j.git", d4j], ROOT / "git-clone.log")
run_logged(["git", "checkout", "{D4J_REVISION}"], ROOT / "git-checkout.log", cwd=d4j)
revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=d4j, text=True).strip()
assert revision == "{D4J_REVISION}", revision
run_logged(["cpanm", "--installdeps", "."], ROOT / "cpanm-install.log", cwd=d4j)
run_logged(["bash", "init.sh"], ROOT / "defects4j-init.log", cwd=d4j)
env = dict(os.environ, JAVA_HOME=str(JAVA_HOME), TZ="America/Los_Angeles")
env["PATH"] = str(JAVA_HOME / "bin") + os.pathsep + str(d4j / "framework/bin") + os.pathsep + env.get("PATH", "")
run_logged([str(JAVA_HOME / "bin/java"), "-version"], ROOT / "java-version.log", env=env)
for project in ("Compress", "Jsoup", "Time"):
    run_logged([str(d4j / "framework/bin/defects4j"), "info", "-p", project],
               ROOT / f"defects4j-info-{{project}}.log", env=env)
(ROOT / "preflight.json").write_text(json.dumps({{
    "preflight_passed": True, "queue_sha256": expected_queue_sha,
    "script_sha256": expected_script_sha, "jdk_sha256": expected_jdk_sha,
    "jdk_version": "11.0.32.1", "defects4j_revision": revision,
    "holdout_rows": 24, "patches_opened": False, "model_evaluated": False,
    "training_executed": False
}}, indent=2))
print("PREFLIGHT_OK: pinned Defects4J, Java 11, and 24 patch-free rows", flush=True)
'''

reproduce = '''import json, os, pathlib, shutil, subprocess, sys, zipfile

ROOT = pathlib.Path("/kaggle/working/new-holdout-reproduction")
D4J = ROOT / "defects4j/framework/bin/defects4j"
JAVA_HOME = next((ROOT / "jdk11").glob("jdk-11.0.32.1+1"))
OUT = ROOT / "reproduction-v1"
command = [sys.executable, str(ROOT / "reproduce_defects4j.py"),
           "--review", str(ROOT / "reproduction_queue.jsonl"), "--out", str(OUT),
           "--defects4j", str(D4J), "--java-home", str(JAVA_HOME)]
print("Starting the single bounded 24-case reproduction batch.", flush=True)
proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, bufsize=1)
try:
    for line in proc.stdout:
        print(line, end="", flush=True)
finally:
    code = proc.wait()
    manifest = OUT / "reproduction_manifest.json"
    summary = json.loads(manifest.read_text()) if manifest.exists() else {
        "complete": False, "attempted": 0, "statuses": {}, "training_executed": False
    }
    # Export evidence and metadata, excluding bulky source worktrees.
    archive_path = ROOT / "new-holdout-reproduction-artifacts.zip"
    summary["runner_returncode"] = code
    summary["archive"] = archive_path.name
    (ROOT / "runner_status.json").write_text(json.dumps(summary, indent=2))
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in ROOT.rglob("*"):
            if not path.is_file() or "worktree" in path.parts or path == archive_path:
                continue
            rel = path.relative_to(ROOT)
            # Keep only small setup logs and the reproducibility evidence bundle;
            # do not export downloaded project repositories, JDKs, or source trees.
            if rel.parts[0] == "reproduction-v1" or rel.name in {
                "reproduction_queue.jsonl", "reproduce_defects4j.py", "preflight.json",
                "runner_status.json"
            } or rel.suffix == ".log":
                zf.write(path, rel)
    print("RUNNER_STATUS", json.dumps(summary), flush=True)
if code:
    raise RuntimeError("Reproduction batch returned nonzero; inspect archived partial evidence")
'''

OUT.mkdir(parents=True, exist_ok=True)
notebook = {
    "cells": [
        {"cell_type": "markdown", "metadata": {}, "source": [
            "# Defects4J reserved holdout reproduction (private, CPU)\n",
            "\n",
            "Reproduction only for 24 reserved cases (Compress/Jsoup/Time). This does not open patches, train, or evaluate a model. The queue, source script, Defects4J revision, and JDK archive are SHA-verified before use. Each checkout, compile, and test has the existing bounded timeout.\n"
        ]},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": setup.splitlines(keepends=True)},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": reproduce.splitlines(keepends=True)},
    ],
    "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                 "language_info": {"name": "python", "version": "3.10.12"}},
    "nbformat": 4, "nbformat_minor": 5,
}
(OUT / "reproduction.ipynb").write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8")
(OUT / "kernel-metadata.json").write_text(json.dumps({
    "id": KAGGLE_ID, "title": "IDP Defects4J New Holdout Reproduction v1",
    "code_file": "reproduction.ipynb", "language": "python", "kernel_type": "notebook",
    "is_private": True, "enable_gpu": False, "enable_internet": True,
    "dataset_sources": [], "competition_sources": [], "kernel_sources": []
}, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"kernel_dir": str(OUT), "queue_sha256": queue_sha,
                  "reproduction_script_sha256": script_sha, "jdk_archive_sha256": jdk_sha,
                  "notebook_sha256": sha(OUT / "reproduction.ipynb"),
                  "metadata_sha256": sha(OUT / "kernel-metadata.json")}, indent=2))
