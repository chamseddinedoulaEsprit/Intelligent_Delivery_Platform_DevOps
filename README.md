# Intelligent Delivery Platform

**Know why your pipeline failed — with evidence, not guesses.**

The Intelligent Delivery Platform (IDP) diagnoses CI/CD pipelines. It imports GitHub Actions runs or synthetic commits, and specialized engines compute the facts: the failing step, the critical path, risky changes and anomalies. Locally hosted LLMs (Qwen3-4B fine-tuned with QLoRA, plus Llama 3.1 8B as the orchestrator) explain those facts. Guardrails reject any claim the evidence does not support. A human authorizes every action, and no LLM can deploy, run a command or change an external CI.

Advanced Data Science Project · Final defense · Supervisor: Mohamed Aziz KASSEB

---

## Contents

1. [Architecture](#1-architecture)
2. [Requirements](#2-requirements)
3. [Installation](#3-installation)
4. [Running the platform](#4-running-the-platform)
5. [Presentation and poster](#5-presentation-and-poster)
6. [Tests](#6-tests)
7. [Reproducing the fine-tuned models](#7-reproducing-the-fine-tuned-models)
8. [Project structure](#8-project-structure)
9. [Configuration](#9-configuration)
10. [Security and limits](#10-security-and-limits)
11. [Further documentation](#11-further-documentation)

---

## 1. Architecture

```
 Browser ──► Demo portal :8010  (Windows · Django 5.2 + Channels/daphne · SQLite)
              │   ├─ portal_worker    runs analyses, the Agent and the guardrails
              │   └─ delivery_worker  imports commits / GitHub Actions runs
              │
              ├──► Analysis backend :8005  (Ubuntu WSL · model_workflow.server · 16 capabilities)
              │
              └──► Ollama :11434  (Ubuntu WSL · loopback only)
                     ├─ llama3.1:8b                                        Agent planner / orchestrator
                     ├─ idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m  developer      (BO1)
                     ├─ idp-qwen3-code-localization-base:q4_k_m             investigation (BO2)
                     ├─ idp-qwen3-iac-305:contract-v2-q4_k_m                security      (BO3)
                     └─ idp-qwen3-anomaly-403:nab-v1-q4_k_m                 delivery      (BO4)

 Optional: GitHub API (run import, token GH_T) · Gemini (external audit of explanations, GEMINI_API_KEY)
```

The process has three layers:

- Deterministic engines compute every number.
- The LLMs only read those numbers and explain them.
- The orchestrator checks each explanation against the computed facts: units, authorization claims, and "confirmed by" wording without a source. It rejects explanations that fail.

All three services listen on `127.0.0.1` only.

## 2. Requirements

| Component | Version used and verified |
|---|---|
| OS | Windows 11 with WSL 2. Distribution **Ubuntu 24.04** (named `Ubuntu` in `wsl -l -v`) |
| Python (Windows, portal) | 3.12.3 |
| Python (WSL, backend) | 3.12.3, the Ubuntu 24.04 system Python |
| Ollama (inside WSL) | 0.40.3 |
| Git | 2.44 |
| Node.js / npm (presentation only) | 20.11 / 10.2 |
| Hardware | 16 GB RAM recommended. A GPU is optional: with 4 GB of VRAM the models run, slowly. |
| Disk | About 16 GB for the five Ollama models |

> **Keep the clone path short.** Windows refuses a process working directory longer than 260 characters, and the demo seed creates folders about 120 characters deep inside the repository. A root such as `C:\idp\` or `C:\Users\<you>\projects\idp\` is safe.

## 3. Installation

All commands run from the repository root unless stated otherwise.

### 3.1 Clone

```powershell
git clone <repository-url> C:\idp
cd C:\idp
```

### 3.2 Portal environment (Windows)

The portal and its workers use the virtual environment `devops_portal\.venv`. The launch scripts expect it at this exact path.

```powershell
py -3.12 -m venv devops_portal\.venv
devops_portal\.venv\Scripts\python.exe -m pip install -r artifacts\adsp-prototype-validation-final\demo\devops_portal\requirements-lock.txt
devops_portal\.venv\Scripts\python.exe -m pip check
```

`requirements-lock.txt` is the exact freeze of the environment the tests were run with: 40 packages, including Django 5.2.18, channels 4.3.2 and daphne 4.2.3. `requirements.txt` in the same folder lists only the direct dependencies.

### 3.3 Backend environment (Ubuntu WSL)

```bash
# inside WSL: wsl -d Ubuntu
cd /mnt/c/idp
sudo apt install -y python3.12-venv curl
python3.12 -m venv .venv-wsl
.venv-wsl/bin/python -m pip install -r model_workflow/requirements.profile107.txt
.venv-wsl/bin/python -m pip check
```

`model_workflow/requirements.profile107.txt` includes `lab/requirements.ollama.lock.txt` and pins all 41 packages the backend imports, among them Flask 3.0.3, numpy, pandas, scikit-learn and transformers 4.56.2. The backend needs Linux because it uses `fcntl`, so do not start it from Windows Python.

### 3.4 Ollama and the models (Ubuntu WSL)

```bash
curl -fsSL https://ollama.com/install.sh | sh     # or a pinned 0.40.x release
OLLAMA_HOST=127.0.0.1:11434 ollama serve &          # loopback only
ollama pull llama3.1:8b
```

The four fine-tuned Qwen3 models are **not stored in Git** (`*.gguf` and `*.safetensors` are ignored for size). Each one is an *export folder* that contains `manifest.json`, a Q4_K_M `.gguf` file and its `Modelfile`. You can get these folders in two ways:

- download them from the team's Kaggle conversion notebooks, listed in [section 7](#7-reproducing-the-fine-tuned-models);
- rebuild them yourself with the same notebooks.

Then import each one. The installer checks the SHA-256 hashes against the manifest, runs `ollama create`, and runs a strict smoke test:

```bash
.venv-wsl/bin/python -m model_workflow.install_profile_107 --export <export-dir-1.07>
.venv-wsl/bin/python -m model_workflow.install_profile_305 --export <export-dir-3.05>
.venv-wsl/bin/python -m model_workflow.install_profile_403 --export <export-dir-4.03>
.venv-wsl/bin/python -m model_workflow.install_profile_404_base --export <export-dir-base>
ollama list      # the five tags of section 1 must be listed
```

### 3.5 Initialize the demo database (Windows, first run only)

The database `runtime/portal.sqlite3` is not in Git. Create it, create an account, and load the synthetic demo repository. That repository holds three commits: healthy, then a regression, then the fix.

```powershell
$env:PYTHONPATH = (Get-Location).Path
$py = "$PWD\devops_portal\.venv\Scripts\python.exe"
New-Item -ItemType Directory -Force artifacts\real-devops-integration-review\live-check | Out-Null   # allowed root for imported repositories
cd artifacts\adsp-prototype-validation-final\demo\devops_portal

& $py -B manage.py migrate --settings=portal.demo_settings
& $py -B manage.py createsuperuser --settings=portal.demo_settings            # choose your own username and password
& $py -B manage.py seed_delivery_demo --username <your-username> --settings=portal.demo_settings
& $py -B manage.py check_local_readiness --settings=portal.demo_settings       # expect "pending_migrations": 0
cd ..\..\..
```

**Optional: import real GitHub Actions runs.** The token is read from the `GH_T` environment variable only and is never printed.

```powershell
$env:GH_T = '<a fine-grained token with read-only Actions access>'
& $py -B manage.py import_runs --user <your-username> --repository <repository-id> --workflow-id <workflow-id> --limit 5 --settings=portal.demo_settings
```

## 4. Running the platform

Start the three services **in this order**: Ollama, then the backend, then the portal.

**1. Ollama (WSL)**, if it is not already running:

```bash
OLLAMA_HOST=127.0.0.1:11434 ollama serve &
```

**2. Analysis backend on :8005 (WSL):**

```bash
cd /mnt/c/idp
.venv-wsl/bin/python -B -m model_workflow.start_presentation_service
```

The command waits for `http://127.0.0.1:8005/health/live`, which takes about 15 to 25 s, and writes its log to `artifacts/application-start-20261014/service.log`. On first start it creates `lab/results/review-v2-service/auth.json`, which holds a random **operator** token and a random **viewer** token. Keep this file private.

**3. Demo portal on :8010 and its two workers (Windows PowerShell):**

```powershell
powershell -ExecutionPolicy Bypass -File artifacts\adsp-prototype-validation-final\start_demo.ps1
```

The script does the following:

- stops any previous demo instance;
- loads `GEMINI_API_KEY` and `GH_T` from your *user* environment variables, without printing them;
- starts `portal_worker` and `delivery_worker`, then the portal;
- checks that :8010, the workers, :8005 and :11434 respond.

Then open **http://127.0.0.1:8010/**, sign in with your Django account, and paste the operator token from `auth.json` into the backend connection form. The token is stored only in your session.

<details>
<summary>Manual start, without the script</summary>

```powershell
$env:PYTHONPATH = (Get-Location).Path
$env:SSL_CERT_FILE = & devops_portal\.venv\Scripts\python.exe -c "import certifi; print(certifi.where())"
cd artifacts\adsp-prototype-validation-final\demo\devops_portal
# two separate terminals:
..\..\..\..\devops_portal\.venv\Scripts\python.exe -B manage.py portal_worker   --settings=portal.demo_settings
..\..\..\..\devops_portal\.venv\Scripts\python.exe -B manage.py delivery_worker --settings=portal.demo_settings
# third terminal, from the repository root:
devops_portal\.venv\Scripts\python.exe -B artifacts\adsp-prototype-validation-final\launch.py
```

`launch.py` refuses to start if the demo database is missing or not migrated. It serves only on `127.0.0.1:8010`.
</details>

**Demo path:**

1. Open the *DevOps space* and choose the synthetic repository.
2. Open the regression commit.
3. Run the pipeline analysis.
4. Read the Agent's plan, the specialists' results, the critical path and the guardrail verdicts.

## 5. Presentation and poster

The defense deck is a React 18 and Vite 5 application in [`validation final/presentation/`](validation%20final/presentation/).

```powershell
cd "validation final\presentation"
npm ci                      # exact versions from package-lock.json
npm run dev                 # http://localhost:5173
npm run build               # dist/index.html runs offline; keep the whole dist/ folder together (videos, poster)
node poster\build-poster.mjs   # A2 single-page poster: poster\IDP-poster-A2.pdf/.png and public\poster.png
```

Keyboard shortcuts:

| Key | Action |
|---|---|
| → / Space | next |
| ← | previous |
| F | full screen (there is also a button) |
| L | laser pointer |
| O | overview |
| T | light / dark theme |
| N | speaker notes |
| C / R | timer: pause / reset |
| ? | help |

The demo and promo videos live in `public/demo.mp4` and `public/promo.mp4`; configure them in `src/config.js`. A GitHub Pages workflow is provided in `.github/workflows/deploy-presentation.yml`. Details are in [`validation final/README.md`](validation%20final/README.md).

## 6. Tests

**Portal (Windows)** — 520 tests, about 8 minutes. The suite runs on a temporary test database, so it does not touch `portal.sqlite3`.

Run it in two conditions:

- **from the full clone**, because some tests read tracked files elsewhere in the repository;
- **with the external-review key cleared**, because with `GEMINI_API_KEY` set the Agent adds a real external audit step and two orchestrator tests that expect the offline path fail.

```powershell
$env:PYTHONPATH = (Get-Location).Path
Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue   # this terminal only
cd artifacts\adsp-prototype-validation-final\demo\devops_portal
..\..\..\..\devops_portal\.venv\Scripts\python.exe -B manage.py test --settings=portal.demo_settings
```

**Backend (WSL)** — 26 tests, about 10 s:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m unittest model_workflow.test_workflow model_workflow.test_review model_workflow.test_server_jsonschema_dependency -v
```

**Readiness check** of the running stack (portal database, migrations, backend):

```powershell
..\..\..\..\devops_portal\.venv\Scripts\python.exe -B manage.py check_local_readiness --settings=portal.demo_settings
```

## 7. Reproducing the fine-tuned models

Every specialist is a QLoRA adapter on **Qwen/Qwen3-4B-Instruct-2507**, pinned at revision `cdbee75f17c01a7cc42f958dc650907174af0554`. It was trained on a Kaggle T4 GPU, merged into the base model, converted to GGUF and quantized to **Q4_K_M** with llama.cpp. Each step is a Kaggle notebook versioned in [`training_kaggle/`](training_kaggle/):

| Profile → Ollama tag | Training notebook (GPU) | Conversion notebook (merge → GGUF) |
|---|---|---|
| 1.07 incident retrieval → `idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m` | `submission-selected-107-gitbugs-v1/training.ipynb` (corrected: `…-corrected-v4`) | `submission-profile107-gguf-v3-20261012/conversion.ipynb` |
| 3.05 IaC security → `idp-qwen3-iac-305:contract-v2-q4_k_m` | `submission-profile-3-05-contract-v2-20261012/training.ipynb` | `submission-profile305-gguf-v1-20261012/conversion.ipynb` |
| 4.03 anomaly detection (NAB) → `idp-qwen3-anomaly-403:nab-v1-q4_k_m` | `submission-selected-real-source-v1-20261012/prepared/4.03/training.ipynb` | `submission-profile403-gguf-v1-20261012/conversion.ipynb` |
| Code localization (base, no adapter) → `idp-qwen3-code-localization-base:q4_k_m` | — | `kaggle-local-qwen3-base-gguf/conversion.ipynb` |

To reproduce with the Kaggle CLI:

1. Install the Kaggle CLI in a separate environment and authenticate.
2. Add `HF_TOKEN` as a Kaggle secret.
3. In each folder, set your own account in `kernel-metadata.json`.
4. Push and run the notebooks:

   ```bash
   kaggle kernels push   -p training_kaggle/<training-folder>      # QLoRA training, GPU
   kaggle kernels push   -p training_kaggle/<conversion-folder>    # merge + GGUF Q4_K_M (its kernel_sources point to the training run)
   kaggle kernels output <account>/<conversion-kernel> -p <export-dir>
   ```

5. Import each export with the installers of [section 3.4](#34-ollama-and-the-models-ubuntu-wsl).

Each folder's `PREPARATION.json` and `manifest.json` record the base revision, the dataset hashes and the adapter and GGUF SHA-256. The installers refuse any export whose hashes do not match. The data sources and licences are documented in `training_kaggle/DATA_USE_AND_RELEASE.md` and `training_kaggle/LICENSE_RESEARCH_20261009.md`. Training on new hardware produces a new adapter with new hashes; record its manifest and do not overwrite the existing one.

## 8. Project structure

```
.
├── artifacts/
│   ├── adsp-prototype-validation-final/      ★ the demo application
│   │   ├── demo/devops_portal/               Django portal (port 8010)
│   │   │   ├── portal/                       settings (demo_settings.py), ASGI/Channels routing
│   │   │   ├── delivery/                     DevOps space: repositories, commits, pipeline runs, GitHub import
│   │   │   ├── supervisor/                   Agent orchestrator, guardrails, explanation synthesis
│   │   │   ├── console/                      backend connection, portal_worker, analysis UI
│   │   │   ├── workflow/                     projects, Git reader, job runs
│   │   │   ├── prototype_lab/                validation lab (16 selected ideas)
│   │   │   ├── templates/                    HTML templates
│   │   │   └── requirements*.txt             pinned dependencies
│   │   ├── start_demo.ps1 · launch.py        launchers
│   │   └── evidence/                         recorded verification results
│   └── …                                     dated evaluation reports and evidence (one folder per review)
├── model_workflow/                           analysis backend (port 8005): server, 16 capabilities, profiles,
│                                             Ollama model installers, tests
├── platform_lab/                             backend runtime base: job store, authentication, API
├── delivery_agents/ · explainer_core/        specialist contracts and explanation core used by the portal
├── analysis_framework/ · analysis_services/  deterministic engines (critical path, coverage, …)
├── cicd_critical_path/ · change_coverage/ · hybrid_analyzers/
├── lab/                                      research lab: Voting App, Ollama campaigns, lock files
├── training_kaggle/                          QLoRA training and GGUF conversion notebooks, data provenance
├── validation final/
│   ├── presentation/                         React + Vite defense deck, poster generator
│   └── exigences-evaluation.md               assessment requirements and deliverables tracking
├── video_editing/                            scripts that edited the demo video (FFmpeg + Python)
├── docs/                                     reports, architecture notes, review guides
├── tests_*/                                  unit tests of the research modules
└── .github/workflows/deploy-presentation.yml GitHub Pages deployment of the deck
```

Ignored by Git, and so created locally:

- the virtual environments (`devops_portal/.venv`, `.venv-wsl`);
- SQLite databases (`runtime/`);
- results (`lab/results/`);
- model weights (`*.gguf`, `*.safetensors`);
- tokens (`**/auth.json`, `.env`);
- `node_modules/` and `dist/`.

## 9. Configuration

All settings are optional environment variables. The defaults match the installation above.

| Variable | Default | Purpose |
|---|---|---|
| `PORTAL_SECRET_KEY` | generated into `runtime/development-secret` | Django secret key |
| `IDP_API` | `http://127.0.0.1:8005` | analysis backend URL |
| `IDP_OLLAMA` | `http://127.0.0.1:11434` | Ollama endpoint |
| `IDP_AGENTIC_ORCHESTRATOR_MODEL` | `llama3.1:8b` | Agent planner |
| `IDP_DEVELOPER_MODEL` / `IDP_INVESTIGATION_MODEL` / `IDP_SECURITY_MODEL` / `IDP_DELIVERY_MODEL` | the four Qwen3 tags | specialist model for each business objective |
| `GH_T` | — | GitHub token for `import_runs` (read-only) |
| `GEMINI_API_KEY` | — | optional external audit of the Agent's explanations; the guardrails still re-check every rewrite |

## 10. Security and limits

- All services bind to `127.0.0.1`. The demo uses `runserver --insecure` to serve static files on loopback; a real deployment needs `collectstatic` and a proper web server with TLS.
- Never commit, show or screen-share these:
  - `auth.json` files;
  - `GH_T`;
  - `GEMINI_API_KEY`;
  - `PORTAL_SECRET_KEY`.

  They are gitignored, and the token forms use Django's sensitive-parameter filters.
- The LLMs advise and explain. They cannot authorize an action, run a command, deploy, change an external CI or create evidence. A human approves every backend request.
- The synthetic repository and fixture runs are labeled as simulations. Measured results come only from executed runs and are recorded with their provenance under `artifacts/`.

## 11. Further documentation

| Topic | Document |
|---|---|
| Demo validation package | [artifacts/adsp-prototype-validation-final/README.md](artifacts/adsp-prototype-validation-final/README.md) |
| Personalized model workflow (CLI campaigns) | [docs/PERSONALIZED_MODELS_WORKFLOW.md](docs/PERSONALIZED_MODELS_WORKFLOW.md) |
| Hybrid 16-idea architecture | [docs/ARCHITECTURE_HYBRIDE_16_QLORA_20261008.md](docs/ARCHITECTURE_HYBRIDE_16_QLORA_20261008.md) |
| Kaggle training guide | [training_kaggle/README.md](training_kaggle/README.md) |
| Research lab (Voting App, Ollama) | [lab/README.md](lab/README.md) · [lab/OLLAMA.md](lab/OLLAMA.md) |
| 31-idea evaluation (historical) | [docs/ideas31/README.md](docs/ideas31/README.md) |
| Defense presentation | [validation final/README.md](validation%20final/README.md) |
