"""Create a private, self-contained Kaggle QLoRA run for weak patch labels."""
import argparse
import base64
import io
import json
import zipfile
from pathlib import Path


def build(out_dir, corpus_dir):
    root = Path(__file__).resolve().parents[1]
    package = root / "training_kaggle"
    corpus = root / corpus_dir
    out = root / out_dir
    if out.exists():
        raise FileExistsError(f"Refusing to overwrite prepared Kaggle kernel: {out}")
    required = ["__init__.py", "localization_contract.py", "train_localization_qlora.py",
                "train_qlora.py", "evaluate_frozen_localization.py", "inspect_localization_weak_corpus.py",
                "evaluate_localization_weak_patch.py"]
    bundle = {name: base64.b64encode((package / name).read_bytes()).decode("ascii") for name in required}
    packed_sources = base64.b64encode(json.dumps(bundle).encode("utf-8")).decode("ascii")
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in corpus.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(corpus).as_posix())
    packed_data = base64.b64encode(zip_buffer.getvalue()).decode("ascii")
    requirements = (package / "requirements.txt").read_text(encoding="utf-8")
    cells = []

    def add(kind, source):
        cell = {"id": f"cell-{len(cells)}", "cell_type": kind, "metadata": {},
                "source": source.splitlines(keepends=True)}
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    add("markdown", """# Qwen3 4B — localisation à supervision faible

Expérience privée et exploratoire sur 38 exemples d’entraînement et 8 de validation, séparés par dépôt. Les cibles sont des chevauchements avec des fichiers modifiés par le patch Defects4J : elles ne sont ni des causes vérifiées ni des annotations humaines. Le notebook s’arrête si le contrôle des données ou l’essai de deux étapes échoue. L’adaptateur final conserve explicitement cette limite.
""")
    add("code", f'''import base64, json, subprocess, sys, zipfile
from pathlib import Path
ROOT = Path("/kaggle/working")
sources = json.loads(base64.b64decode({packed_sources!r}))
package = ROOT / "training_kaggle"
package.mkdir(parents=True, exist_ok=True)
for name, data in sources.items(): (package / name).write_bytes(base64.b64decode(data))
DATA = ROOT / "localization-weak-patch-v3"
DATA.mkdir(exist_ok=True)
archive_path = ROOT / "corpus.zip"
archive_path.write_bytes(base64.b64decode({packed_data!r}))
with zipfile.ZipFile(archive_path) as archive: archive.extractall(DATA)
''')
    add("code", f'''requirements = ROOT / "requirements-idp.txt"
requirements.write_text({requirements!r}, encoding="utf-8")
install = subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(requirements)], text=True, capture_output=True)
(ROOT / "pip-install.log").write_text(install.stdout + "\\n" + install.stderr)
print((install.stdout + "\\n" + install.stderr)[-5000:])
if install.returncode: raise RuntimeError("Dependency installation failed; see pip-install.log")
''')
    add("code", '''command = [sys.executable, "-m", "training_kaggle.train_localization_qlora",
           "--data", str(DATA), "--weak-patch", "--max-length", "2048"]
inspect_run = subprocess.run(command + ["--out", str(ROOT / "localization-weak-inspection"), "--inspect-only"], cwd=ROOT, text=True, capture_output=True)
(ROOT / "corpus-inspection.log").write_text(inspect_run.stdout + "\\n" + inspect_run.stderr)
print(inspect_run.stdout)
if inspect_run.returncode: raise RuntimeError("Corpus inspection failed; see corpus-inspection.log")
''')
    add("code", '''smoke_out = ROOT / "localization-weak-smoke"
run = subprocess.run(command + ["--out", str(smoke_out), "--smoke-steps", "2"],
                     cwd=ROOT, text=True, capture_output=True)
if run.returncode:
    (ROOT / "smoke-failure.log").write_text(run.stdout + "\\n" + run.stderr)
    print(run.stdout[-12000:])
    print(run.stderr[-12000:])
    raise RuntimeError("Two-step QLoRA smoke test failed; full training blocked")
print(run.stdout[-5000:])
adapter = smoke_out / "adapter"
assert (adapter / "adapter_config.json").is_file()
assert any((adapter / name).is_file() for name in ("adapter_model.safetensors", "adapter_model.bin"))
metrics = json.loads((smoke_out / "training_metrics.json").read_text())
assert metrics.get("train_loss") is not None and float(metrics["train_loss"]) == float(metrics["train_loss"])
history = json.loads((smoke_out / "training_log_history.json").read_text())
grad_norms = [float(item["grad_norm"]) for item in history if item.get("grad_norm") is not None]
assert grad_norms and all(value > 0 and value == value for value in grad_norms), "Smoke test did not record finite nonzero gradients"
assert (smoke_out / "validation_loss.json").is_file()
smoke_check = {"passed": True, "steps": 2, "train_loss": metrics["train_loss"],
               "finite_nonzero_gradient_steps": len(grad_norms), "adapter_saved": True,
               "expert_validated": False, "causal_validated": False}
(ROOT / "weak-smoke-check.json").write_text(json.dumps(smoke_check, indent=2))
print(json.dumps(smoke_check, indent=2))
''')
    add("code", '''smoke_check = json.loads((ROOT / "weak-smoke-check.json").read_text())
assert smoke_check.get("passed") is True, "Full run is blocked until the two-step smoke test passes"
full_out = ROOT / "localization-weak-patch-v3-qwen3-4b-qlora"
full_run = subprocess.run(command + ["--out", str(full_out)], cwd=ROOT, text=True, capture_output=True)
(ROOT / "full-training.log").write_text(full_run.stdout + "\\n" + full_run.stderr)
print((full_run.stdout + "\\n" + full_run.stderr)[-12000:])
if full_run.returncode: raise RuntimeError("Full QLoRA training failed; see full-training.log")
manifest = json.loads((full_out / "manifest.json").read_text())
assert manifest["supervision"] == "weak_patch_file_overlap"
assert manifest["expert_validated"] is False and manifest["causal_validated"] is False
print("Weak-supervision QLoRA run complete:", full_out)
''')
    add("code", '''evaluation_out = ROOT / "localization-weak-patch-v3-evaluation"
evaluation_run = subprocess.run([sys.executable, "-m", "training_kaggle.evaluate_localization_weak_patch",
    "--data", str(DATA), "--adapter", str(full_out / "adapter"), "--out", str(evaluation_out)],
    cwd=ROOT, text=True, capture_output=True)
(ROOT / "weak-evaluation.log").write_text(evaluation_run.stdout + "\\n" + evaluation_run.stderr)
print((evaluation_run.stdout + "\\n" + evaluation_run.stderr)[-10000:])
if evaluation_run.returncode: raise RuntimeError("Weak validation failed; see weak-evaluation.log")
''')
    out.mkdir(parents=True)
    notebook = {"nbformat": 4, "nbformat_minor": 5,
        "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}},
        "cells": cells}
    (out / "training.ipynb").write_text(json.dumps(notebook, ensure_ascii=False), encoding="utf-8")
    metadata = {"id": "chamsdl/idp-qwen3-localization-weak-patch-v1",
        "title": "IDP Qwen3 Localization Weak Patch v1", "code_file": "training.ipynb",
        "language": "python", "kernel_type": "notebook", "is_private": True,
        "enable_gpu": True, "enable_internet": True, "dataset_sources": [],
        "competition_sources": [], "kernel_sources": []}
    (out / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Prepared self-contained private Kaggle kernel: {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--corpus", required=True)
    args = parser.parse_args()
    build(args.out, args.corpus)
