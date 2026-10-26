"""Build a private CPU-only Kaggle access diagnostic; never embeds credentials."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = '''import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

report = {"training_executed": False, "expert_validated": False,
          "gpu_requested": False, "hf_secret_available": False,
          "llama_access": "not_checked"}
try:
    from kaggle_secrets import UserSecretsClient
    token = UserSecretsClient().get_secret("HF_TOKEN")
    report["hf_secret_available"] = bool(token)
except Exception:
    report["llama_access"] = "missing_or_unauthorized_HF_TOKEN_secret"
else:
    if token:
        try:
            request = Request(
                "https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct/resolve/main/config.json",
                headers={"Authorization": "Bearer " + token})
            with urlopen(request, timeout=30) as response:
                config = json.load(response)
            report["llama_access"] = "accessible"
            report["model_type"] = config.get("model_type")
        except HTTPError as exc:
            report["llama_access"] = "http_" + str(exc.code)
        except Exception:
            report["llama_access"] = "network_or_response_error"
    del token
report["input_directories"] = sorted(p.name for p in Path("/kaggle/input").iterdir()) if Path("/kaggle/input").exists() else []
Path("/kaggle/working/preflight.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
'''


def build():
    out = HERE / "preflight"
    out.mkdir(exist_ok=True)
    notebook = {"nbformat": 4, "nbformat_minor": 5,
                "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
                "cells": [{"cell_type": "code", "metadata": {}, "execution_count": None,
                           "outputs": [], "source": CODE.splitlines(keepends=True)}]}
    (out / "preflight.ipynb").write_text(json.dumps(notebook, indent=2), encoding="utf-8")
    metadata = {"id": "chamsdl/idp-llama-access-preflight", "title": "IDP Llama Access Preflight",
                "code_file": "preflight.ipynb", "language": "python", "kernel_type": "notebook",
                "is_private": True, "enable_gpu": False, "enable_internet": True,
                "dataset_sources": [], "competition_sources": [], "kernel_sources": []}
    (out / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")


if __name__ == "__main__":
    build()
