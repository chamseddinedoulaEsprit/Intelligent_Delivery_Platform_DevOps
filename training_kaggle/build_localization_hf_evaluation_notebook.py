"""Build a private Kaggle notebook for the frozen Hugging Face evaluation."""
import argparse
import base64
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--overwrite-unrun-notebook", action="store_true",
                        help="Regenerate this notebook only if it has never been executed and contains no outputs")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    package = root / "training_kaggle"
    out = root / args.out
    if out.exists():
        notebook_path = out / "evaluation.ipynb"
        metadata_path = out / "kernel-metadata.json"
        if not args.overwrite_unrun_notebook or not notebook_path.is_file() or not metadata_path.is_file():
            raise FileExistsError(f"Refusing to overwrite prepared evaluation notebook: {out}")
        existing = json.loads(notebook_path.read_text(encoding="utf-8"))
        if any(cell.get("execution_count") is not None or cell.get("outputs")
               for cell in existing.get("cells", []) if cell.get("cell_type") == "code"):
            raise FileExistsError("Notebook has execution outputs; preserving it unchanged")
    assets = {
        "training_kaggle/__init__.py": package / "__init__.py",
        "training_kaggle/evaluate_frozen_localization.py": package / "evaluate_frozen_localization.py",
        "training_kaggle/evaluate_localization_hf_conditions.py": package / "evaluate_localization_hf_conditions.py",
        "model_workflow/__init__.py": root / "model_workflow" / "__init__.py",
        "model_workflow/localization_guard.py": root / "model_workflow" / "localization_guard.py",
    }
    encoded = {name: base64.b64encode(path.read_bytes()).decode("ascii") for name, path in assets.items()}
    requirements = (package / "requirements.txt").read_text(encoding="utf-8")
    cells = []

    def add(kind, source):
        cell = {"id": f"hf-eval-{len(cells)}", "cell_type": kind, "metadata": {},
                "source": source.splitlines(keepends=True)}
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    add("markdown", """# Qwen3-4B — évaluation Hugging Face (sans Ollama)

Cette campagne ne mesure que le modèle et la consigne. Elle n’évalue pas la route API. Elle compare la base et l’adaptateur vérifiés sur les mêmes 8 exemples de validation gelés : A (consigne actuelle), B (consigne détaillée), C (B + JSON Schema contraint uniquement si `lm-format-enforcer` est déjà installé et passe son contrôle de compatibilité). Les baselines premier candidat, BM25 et aléatoire ainsi qu’un lot d’abstention synthétique sont rapportés séparément.

Avant d’exécuter : attache comme entrée Kaggle la sortie/dataset contenant `validation.jsonl` et l’adaptateur de la campagne faible. Le notebook découvre les fichiers par leurs SHA-256 attendus, refuse zéro ou ambiguïté, et ne suppose pas de chemin Kaggle. Il ne modifie aucun ancien résultat. Toutes les générations brutes, décisions du garde-fou, métriques, longueurs et empreintes sont écrites dans un nouveau dossier de `/kaggle/working` puis archivées en ZIP.

Le modèle est chargé depuis Hugging Face à la révision verrouillée, en NF4 + double quantification, `float16` comme à l’entraînement, sur Tesla T4. Prompts supérieurs à 2048 tokens provoquent un arrêt, sans troncature. Température documentée à 0 et décodage greedy (`do_sample=False`), seed 42.
""")

    add("code", f'''import base64, json, subprocess, sys
from pathlib import Path
ROOT = Path("/kaggle/working")
ASSETS = json.loads({json.dumps(json.dumps(encoded))})
for rel, payload in ASSETS.items():
    target = ROOT / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(base64.b64decode(payload))
requirements = ROOT / "requirements-hf-eval.txt"
requirements.write_text({requirements!r}, encoding="utf-8")
install = subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(requirements)],
                         text=True, capture_output=True)
(ROOT / "hf-eval-pip-install.log").write_text(install.stdout + "\\n" + install.stderr, encoding="utf-8")
print((install.stdout + "\\n" + install.stderr)[-5000:])
if install.returncode:
    raise RuntimeError("Dependency installation failed; see /kaggle/working/hf-eval-pip-install.log")
import jsonschema, torch, transformers, peft, bitsandbytes
print({{"jsonschema": jsonschema.__version__, "torch": torch.__version__,
       "transformers": transformers.__version__, "peft": peft.__version__,
       "bitsandbytes": bitsandbytes.__version__, "cuda": torch.cuda.is_available(),
       "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}})
if not torch.cuda.is_available() or torch.cuda.get_device_name(0) != "Tesla T4":
    raise RuntimeError("Expected Kaggle Tesla T4 CUDA runtime")
''')

    add("code", '''import os
os.environ["PYTHONPATH"] = str(ROOT) + os.pathsep + os.environ.get("PYTHONPATH", "")
input_root = Path("/kaggle/input")
input_inventory = [{"path": str(p), "bytes": p.stat().st_size}
                   for p in sorted(input_root.rglob("*")) if p.is_file()]
(ROOT / "hf-eval-input-inventory.json").write_text(json.dumps(input_inventory, indent=2), encoding="utf-8")
print("KAGGLE_INPUT_INVENTORY", json.dumps(input_inventory, ensure_ascii=False), flush=True)
run = subprocess.run([sys.executable, "-m", "training_kaggle.evaluate_localization_hf_conditions"],
                     cwd=ROOT, text=True, capture_output=True, env=os.environ.copy())
(ROOT / "hf-evaluation-run.log").write_text(run.stdout + "\\n" + run.stderr, encoding="utf-8")
print(run.stdout[-10000:])
if run.returncode:
    print(run.stderr[-12000:])
    raise RuntimeError("Evaluation stopped. Inner evaluator traceback follows:\\n" + run.stderr[-12000:])
''')

    add("markdown", """## Lecture des résultats

Condition C est explicitement `not_executed` si la bibliothèque de décodage contraint ne passe pas le contrôle. Les sorties non conformes restent des échecs ; aucune réparation JSON n’est appliquée. `rejected_by_guard` est distinct de `model_abstained`. Les cibles d’évaluation sont le chevauchement faible avec les fichiers de patch, jamais une vérité causale. La revue des citations reste à remplir par une personne humaine.
""")

    out.mkdir(parents=True, exist_ok=True)
    notebook = {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}},
        "cells": cells,
    }
    (out / "evaluation.ipynb").write_text(json.dumps(notebook, ensure_ascii=False), encoding="utf-8")
    kernel = {"id": "chamsdl/idp-qwen3-localization-hf-eval-v1",
              "title": "IDP Qwen3 Localization HF Eval v1", "code_file": "evaluation.ipynb",
              "language": "python", "kernel_type": "notebook", "is_private": True,
              "enable_gpu": True, "enable_internet": True,
              "dataset_sources": ["chamsdl/idp-qwen3-localization-hf-eval-input-v1"],
              "competition_sources": [], "kernel_sources": []}
    (out / "kernel-metadata.json").write_text(json.dumps(kernel, indent=2), encoding="utf-8")
    print(f"Created {out / 'evaluation.ipynb'}")


if __name__ == "__main__":
    main()
