"""Collect the submitted 4.04 diagnostic run once; never install or activate it."""
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
KERNEL = "chamsdl/idp-profile-4-04-contract-v2"
OUTPUT = ROOT / "training_kaggle/results/profile404-contract-v2-completed-20261013"


def now():
    return datetime.now(timezone.utc).isoformat()


def main():
    audit = ROOT / "training_kaggle/results" / (
        "profile404-contract-v2-monitor-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    audit.mkdir(parents=True, exist_ok=False)
    try:
        deadline = time.monotonic() + 14400
        while time.monotonic() < deadline:
            run = subprocess.run(["kaggle", "kernels", "status", KERNEL], cwd=ROOT,
                                 capture_output=True, text=True, timeout=60)
            status = run.stdout + run.stderr
            with (audit / "status.log").open("a", encoding="utf-8") as log:
                log.write(now() + "\n" + status + "\n")
            if run.returncode:
                raise RuntimeError("Kaggle status failed; inspect status.log")
            if "KernelWorkerStatus.COMPLETE" in status:
                break
            if any(s in status for s in ("KernelWorkerStatus.ERROR", "KernelWorkerStatus.CANCEL")):
                raise RuntimeError("Kaggle run did not complete")
            time.sleep(60)
        else:
            raise TimeoutError("Kaggle run did not finish within four hours")
        OUTPUT.mkdir(parents=True, exist_ok=False)
        run = subprocess.run(["kaggle", "kernels", "output", KERNEL, "-p", str(OUTPUT)],
                             cwd=ROOT, capture_output=True, text=True, timeout=1800)
        (audit / "download.log").write_text(run.stdout + run.stderr, encoding="utf-8")
        if run.returncode:
            raise RuntimeError("Kaggle output download failed")
        manifests = list(OUTPUT.rglob("SHA256.json"))
        roots = [path for path in manifests if path.parent.name.startswith("idp-profile-4-04-")]
        if len(roots) != 1:
            raise RuntimeError("Expected one complete top-level SHA256 manifest")
        result_root = roots[0].parent
        recorded = json.loads(roots[0].read_text(encoding="utf-8"))
        for name, expected in recorded.items():
            path = result_root / name
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError("Output checksum mismatch: " + name)
        comparison = json.loads((result_root / "comparison.json").read_text(encoding="utf-8"))
        receipt = {"collected_at": now(), "kernel": KERNEL, "output": str(result_root),
                   "sha256_entries_verified": len(recorded),
                   "base": comparison.get("base"), "adapter": comparison.get("adapter"),
                   "test_status": "diagnostic_only_after_observed_failure",
                   "application_activated": False, "expert_validated": False}
        (audit / "completed.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
        print(json.dumps(receipt, indent=2))
    except Exception as exc:
        (audit / "failure.json").write_text(json.dumps({"at": now(), "error": str(exc)}), encoding="utf-8")
        raise


if __name__ == "__main__":
    main()
