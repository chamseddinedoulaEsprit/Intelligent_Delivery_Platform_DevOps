# ADSP Agentic AI prototype validation

This is an isolated local demonstration of the 16 selected ideas. It contains
the four-role laboratory, real GitHub import evidence, owner-scoped memory,
bounded fixture execution and Qwen profile smoke tests. It does not generate a
presentation and does not modify the main portal.

## Start

From the repository root:

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B artifacts/adsp-prototype-validation-final/launch.py
```

Open `http://127.0.0.1:8010/validation/`. The isolated demonstration database
already contains the review user and the verified real-pipeline snapshot. The
password is local only; set it interactively with:

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B artifacts/adsp-prototype-validation-final/set_demo_password.py
```

The launch script checks the isolated database and refuses to point at the main
portal database. It installs nothing and applies no migrations.

## Verification

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B artifacts/adsp-prototype-validation-final/verify_demo.py
& .\devops_portal\.venv\Scripts\python.exe -B artifacts/adsp-prototype-validation-final/verify_demo.py full
& .\devops_portal\.venv\Scripts\python.exe -B artifacts/adsp-prototype-validation-final/exercise_demo.py
& .\devops_portal\.venv\Scripts\python.exe -B artifacts/adsp-prototype-validation-final/exercise_demo.py --probe
```

The full result is recorded in `evidence/full-results.json`. Screenshots and
their provenance are listed in `evidence/browser-captures.json`.
