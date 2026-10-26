"""Build a private Kaggle notebook containing only frozen test inputs."""
from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = root / args.out
    if out.exists():
        raise FileExistsError(f"Refusing to overwrite a prepared or executed run: {out}")
    out.mkdir(parents=True)
    assets = {
        "training_kaggle/__init__.py": root / "training_kaggle/__init__.py",
        "training_kaggle/evaluate_frozen_localization.py": root / "training_kaggle/evaluate_frozen_localization.py",
        "training_kaggle/evaluate_localization_hf_conditions.py": root / "training_kaggle/evaluate_localization_hf_conditions.py",
        "training_kaggle/evaluate_localization_ranking_test_hf.py": root / "training_kaggle/evaluate_localization_ranking_test_hf.py",
        "model_workflow/__init__.py": root / "model_workflow/__init__.py",
        "model_workflow/localization_guard.py": root / "model_workflow/localization_guard.py",
    }
    encoded = {rel: base64.b64encode(path.read_bytes()).decode("ascii") for rel, path in assets.items()}
    test_path = root / "training_kaggle/datasets/localization-ranking-test-v4/test-inputs.jsonl"
    encoded_inputs = base64.b64encode(test_path.read_bytes()).decode("ascii")
    requirements = (root / "training_kaggle/requirements.txt").read_text(encoding="utf-8")

    def cell(kind: str, source: str, idx: int):
        value = {"id": f"ranking-one-shot-{idx}", "cell_type": kind, "metadata": {},
                 "source": source.splitlines(keepends=True)}
        if kind == "code":
            value.update(execution_count=None, outputs=[])
        return value

    cells = [
        cell("markdown", """# Frozen one-shot Qwen HF ranking evaluation

This notebook evaluates only the frozen 18-case test input with Qwen base, prompt B, greedy decoding and 512 new-token maximum. It loads no adapter and no patch/reference labels. It saves every raw generation, token IDs/count, stop reason and fail-closed guard decision to `/kaggle/working` and a ZIP. Run this private notebook exactly once; do not edit prompt, inputs, or generation settings.
""", 0),
        cell("code", f'''import base64, json, os, subprocess, sys
from pathlib import Path
ROOT = Path("/kaggle/working")
ASSETS = json.loads({json.dumps(json.dumps(encoded))})
for rel, payload in ASSETS.items():
    target = ROOT / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(base64.b64decode(payload))
data_dir = ROOT / "frozen-inputs"
data_dir.mkdir(exist_ok=True)
(data_dir / "test-inputs.jsonl").write_bytes(base64.b64decode({encoded_inputs!r}))
requirements = ROOT / "ranking-eval-requirements.txt"
requirements.write_text({requirements!r}, encoding="utf-8")
pip = subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(requirements)],
                     text=True, capture_output=True)
(ROOT / "pip-install.log").write_text(pip.stdout + "\\n" + pip.stderr, encoding="utf-8")
print((pip.stdout + "\\n" + pip.stderr)[-5000:])
if pip.returncode:
    raise RuntimeError("Dependency installation failed before generation; see pip-install.log")
import torch
if not torch.cuda.is_available() or torch.cuda.get_device_name(0) != "Tesla T4":
    raise RuntimeError("Expected Kaggle Tesla T4; no model generation has started")
''', 1),
        cell("code", '''import os, subprocess, sys
env = os.environ.copy()
env["IDP_BUNDLE_ROOT"] = str(ROOT)
env["IDP_TEST_INPUT_ROOT"] = str(data_dir)
env["IDP_EVAL_OUT"] = str(ROOT)
run = subprocess.run([sys.executable, "-m", "training_kaggle.evaluate_localization_ranking_test_hf"],
                     cwd=ROOT, env=env, text=True, capture_output=True)
(ROOT / "ranking-eval-stdout.log").write_text(run.stdout, encoding="utf-8")
(ROOT / "ranking-eval-stderr.log").write_text(run.stderr, encoding="utf-8")
print(run.stdout[-12000:])
if run.returncode:
    print(run.stderr[-12000:])
    raise RuntimeError("Evaluation failed. Any partial generations are archived in /kaggle/working.")
''', 2),
    ]
    notebook = {"nbformat": 4, "nbformat_minor": 5,
        "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}},
        "cells": cells}
    (out / "evaluation.ipynb").write_text(json.dumps(notebook, ensure_ascii=False), encoding="utf-8")
    metadata = {"id": "chamsdl/idp-qwen3-localization-ranking-test-v1",
        "title": "IDP Qwen Localization Ranking Test v1", "code_file": "evaluation.ipynb",
        "language": "python", "kernel_type": "notebook", "is_private": True,
        "enable_gpu": True, "enable_internet": True,
        "dataset_sources": [], "competition_sources": [], "kernel_sources": []}
    (out / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
