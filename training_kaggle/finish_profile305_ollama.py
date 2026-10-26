"""Wait for the authorized 3.05 conversion, verify, import and activate it once."""
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KERNEL = "chamsdl/idp-profile305-iac-v2-gguf"


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    audit = ROOT / "lab/local-profile-305" / ("pipeline-" + stamp)
    audit.mkdir(parents=True, exist_ok=False)
    deadline = time.monotonic() + 7200
    while time.monotonic() < deadline:
        run = subprocess.run(["kaggle", "kernels", "status", KERNEL], cwd=ROOT,
                             capture_output=True, text=True, timeout=60)
        status = run.stdout + run.stderr
        with (audit / "status.log").open("a", encoding="utf-8") as log:
            log.write(datetime.now(timezone.utc).isoformat() + "\n" + status)
        if run.returncode:
            raise RuntimeError("Kaggle status unavailable")
        if "KernelWorkerStatus.COMPLETE" in status:
            break
        if any(word in status for word in ("ERROR", "FAILED", "CANCEL")):
            raise RuntimeError("Conversion failed; no installation")
        time.sleep(30)
    else:
        raise TimeoutError("Conversion did not finish within two hours")
    output = "training_kaggle/results/profile305-gguf-completed-v1-20261012"
    stages = [
        ("download", [sys.executable, "training_kaggle/download_profile107_gguf.py",
            "--kernel", KERNEL, "--output", output,
            "--preparation", "training_kaggle/submission-profile305-gguf-v1-20261012/PREPARATION.json"]),
        ("install", ["wsl", "-d", "Ubuntu", "--", "sh", "-lc",
            "cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps && "
            ".venv-wsl/bin/python -m model_workflow.install_profile_305 --export "
            "training_kaggle/results/profile305-gguf-completed-v1-20261012/ollama-profile305-iac-v2-q4km"]),
        ("restart", ["wsl", "-d", "Ubuntu", "--", "sh", "-lc",
            "cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps && "
            ".venv-wsl/bin/python -m model_workflow.restart_score_service"]),
    ]
    for name, command in stages:
        with (audit / (name + ".log")).open("w", encoding="utf-8") as log:
            result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=log, timeout=5400)
        (audit / (name + "-result.json")).write_text(json.dumps({"returncode": result.returncode}))
        if result.returncode:
            raise RuntimeError(name + " failed; logs retained")
    (audit / "completed.json").write_text(json.dumps({"pipeline_completed": True,
        "application_activated": True}))


if __name__ == "__main__":
    main()
