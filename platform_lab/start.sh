#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
test "$(uname -s)" = Linux || { echo "Run inside Ubuntu WSL or Linux." >&2; exit 1; }
idp_python="${IDP_HARD_PYTHON:-.venv-wsl/bin/python}"
test -x "$idp_python" || { echo "Create a separate Linux virtual environment and install platform_lab/requirements.lock.txt." >&2; exit 1; }
export PYTHONDONTWRITEBYTECODE=1
umask 077
exec "$idp_python" -m platform_lab.api "$@"
