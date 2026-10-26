"""Build a self-contained notebook; never submits to Kaggle."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def build():
    cells = []
    def add(kind, text):
        cell = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(keepends=True)}
        if kind == 'code': cell.update(execution_count=None, outputs=[])
        cells.append(cell)
    add('markdown', '# IDP — Qwen3 4B Instruct QLoRA sur Kaggle\n\nNotebook privé. Entraînement distant, pas sur le PC. Choisir GPU et Internet dans Kaggle.\nCréer le secret HF_TOKEN après acceptation de la licence Llama sur Hugging Face.\nLe mode normal exige un corpus réel revu. Le mode LAB_SMOKE teste uniquement la mécanique sur six exemples fictifs.\n')
    requirements = (HERE/'requirements.txt').read_text(encoding='utf-8')
    add('code', 'from pathlib import Path\nimport subprocess, sys\nPath("/kaggle/working/requirements-idp.txt").write_text('+repr(requirements)+')\nsubprocess.run([sys.executable, "-m", "pip", "install", "-r", "/kaggle/working/requirements-idp.txt"], check=True)\n')
    add('markdown', 'Si des bibliothèques étaient déjà importées avant l’installation, redémarrer la session Python avant de continuer.\n')
    add('code', 'import os, torch\nif not torch.cuda.is_available():\n    raise RuntimeError("Sélectionner un GPU Kaggle avant de continuer")\nprint("GPU:", torch.cuda.get_device_name(0), "VRAM GiB:", round(torch.cuda.get_device_properties(0).total_memory/2**30, 1))\nos.environ.pop("HF_TOKEN", None)\nprint("Secret chargé sans affichage")\n')
    add('code', '# Renseigner le chemin réel du dataset attaché, contenant les trois fichiers JSONL.\nDATA_ROOT = None\nLAB_SMOKE = False\n# Un seul GPU est utilisé. Valeurs de départ, pas des hyperparamètres optimaux.\nMAX_LENGTH = 1024\nRANK = 8\nEPOCHS = 1\n')
    source = (HERE/'train_qlora.py').read_text(encoding='utf-8')
    examples = [json.loads(x) for x in (ROOT/'docs/EXEMPLES_CONVERSATIONS_16_20261008.jsonl').read_text(encoding='utf-8').splitlines()]
    diagnostic = [r for r in examples if r['idea_id'] in ('1.01', '2.02', '2.03')]
    add('code', 'import json\nfrom pathlib import Path\nPath("/kaggle/working/train_qlora.py").write_text('+repr(source)+', encoding="utf-8")\nsmoke_rows = json.loads('+repr(json.dumps(diagnostic, ensure_ascii=False))+')\nif LAB_SMOKE:\n    DATA_ROOT = "/kaggle/working/fictional-smoke-splits"\n    Path(DATA_ROOT).mkdir(exist_ok=True)\n    for index, split in enumerate(("train", "validation", "test")):\n        Path(DATA_ROOT, split+".jsonl").write_text("".join(json.dumps(r)+"\\n" for r in smoke_rows[2*index:2*index+2]))\nif not DATA_ROOT:\n    raise ValueError("Attacher les données revues et renseigner DATA_ROOT, ou choisir explicitement LAB_SMOKE=True pour un test fictif")\n')
    add('code', 'import subprocess, sys\nfrom datetime import datetime, timezone\nOUT = "/kaggle/working/idp-" + ("smoke-" if LAB_SMOKE else "qlora-") + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")\ncommand = [sys.executable, "/kaggle/working/train_qlora.py", "--data", DATA_ROOT, "--out", OUT, "--max-length", str(MAX_LENGTH), "--rank", str(RANK), "--epochs", str(EPOCHS)]\nif LAB_SMOKE: command.append("--lab-smoke")\nsubprocess.run(command+["--inspect-only"], check=True)\n')
    add('markdown', 'La cellule suivante télécharge les poids autorisés et entraîne réellement LoRA. Elle consomme le quota GPU. Le test final utilise uniquement system/user en entrée ; les réponses d’oracle restent séparées.\n')
    add('code', 'subprocess.run(command, check=True)\n')
    add('code', 'import shutil\nprint(Path(OUT, "test_metrics.json").read_text())\narchive = shutil.make_archive(OUT, "zip", OUT)\nprint("Archive à télécharger :", archive)\nprint("Sauvegarder une version avec ses outputs dans Kaggle. Expert validé : non, revue sémantique encore nécessaire.")\n')
    notebook = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}}, 'cells': cells}
    for idx, cell in enumerate(cells): cell['id'] = 'idp-cell-' + str(idx)
    (HERE/'IDP_QLORA_KAGGLE.ipynb').write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding='utf-8')
    print('Notebook generated; no remote run submitted')


if __name__ == '__main__': build()
