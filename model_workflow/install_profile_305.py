"""Verify, import, smoke-test and activate the profile 3.05 GGUF in Ollama."""
import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator
from lab.llm import OllamaClient
from .install_profile_107 import BASE_REVISION, sha
from .profile_305 import ACTIVATION, NEXT_CHECK, SCHEMA, SYSTEM, TAG

ROOT = Path(__file__).resolve().parents[1]
PREPARATION = ROOT / "training_kaggle/submission-profile305-gguf-v1-20261012/PREPARATION.json"


def install(directory):
    directory = Path(directory).resolve()
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    preparation = json.loads(PREPARATION.read_text(encoding="utf-8"))
    if (manifest.get("profile_id") != "3.05" or manifest.get("adapter_included") is not True
            or manifest.get("model_revision") != BASE_REVISION
            or manifest.get("adapter_sha256") != preparation["adapter_sha256"]
            or manifest.get("quantization") != "Q4_K_M" or manifest.get("smoke_test_returncode") != 0):
        raise ValueError("Expected exact verified profile 3.05 export")
    weights = (directory / manifest["gguf_file"]).resolve()
    if not weights.is_relative_to(directory) or sha(weights) != manifest["gguf_sha256"]:
        raise ValueError("GGUF hash/path mismatch")
    client = OllamaClient()
    tags = client.request("/api/tags", timeout=5)["models"]
    existing = next((item for item in tags if item["name"] == TAG), None)
    if existing:
        raise FileExistsError("Tag already exists; refusing overwrite")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    audit = ROOT / "lab/local-profile-305" / ("install-" + stamp)
    audit.mkdir(parents=True, exist_ok=False)
    modelfile = audit / "Modelfile"
    modelfile.write_text("FROM " + json.dumps(str(weights)) +
                         "\nPARAMETER temperature 0\nPARAMETER seed 42\nPARAMETER num_ctx 2048\nPARAMETER num_predict 512\n",
                         encoding="utf-8")
    run = subprocess.run(["ollama", "create", TAG, "-f", str(modelfile)],
                         capture_output=True, text=True, timeout=900)
    (audit / "import.json").write_text(json.dumps({"returncode": run.returncode,
        "stdout": run.stdout, "stderr": run.stderr}, ensure_ascii=False), encoding="utf-8")
    if run.returncode:
        raise RuntimeError("Ollama import failed; logs retained")
    context = {"task": "3.05", "evidence_id": "manual-install-305",
        "computed": {"status": "computed", "decision": "no_scoped_violation",
                     "data": {"findings": [], "unsupported_or_missing": []},
                     "limitations": ["Manual integration smoke; bounded analyzer only."],
                     "required": [], "authorizes_execution": False},
        "source": "manual_integration_smoke",
        "objective": "Expliquer le calcul IaC borné fourni, sans prédiction ni cause confirmée."}
    request = {"model": TAG, "stream": False, "think": False, "keep_alive": 0,
        "options": {"temperature": 0, "seed": 42, "num_ctx": 2048, "num_predict": 512},
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": json.dumps(context, ensure_ascii=False)}]}
    (audit / "request.json").write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    response = client.chat(request, timeout=300)
    (audit / "response.json").write_text(json.dumps(response, ensure_ascii=False, indent=2), encoding="utf-8")
    if response.get("done_reason") == "length":
        raise ValueError("Truncated smoke; no repair or retry")
    value = json.loads(response["message"]["content"])
    Draft202012Validator(SCHEMA).validate(value)
    if (value["evidence_ids"] != ["manual-install-305"]
            or value["decision"] != "no_scoped_violation" or value["next_check"] != NEXT_CHECK):
        raise ValueError("Smoke decision/reference/next_check mismatch")
    item = next(item for item in client.request("/api/tags", timeout=5)["models"] if item["name"] == TAG)
    receipt = {"enabled": True, "installed": True, "model": TAG, "model_digest": item["digest"],
        "gguf_sha256": manifest["gguf_sha256"], "adapter_sha256": preparation["adapter_sha256"],
        "smoke_passed": True, "generated_tokens": response.get("eval_count"),
        "stop_reason": response.get("done_reason"), "application_activated": True,
        "status": "prototype", "expert_validated": False,
        "independent_performance_validated": False, "installed_at": datetime.now(timezone.utc).isoformat(),
        "audit_directory": str(audit)}
    (audit / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    ACTIVATION.parent.mkdir(parents=True, exist_ok=True)
    ACTIVATION.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", required=True)
    print(json.dumps(install(parser.parse_args().export), ensure_ascii=False, indent=2))
