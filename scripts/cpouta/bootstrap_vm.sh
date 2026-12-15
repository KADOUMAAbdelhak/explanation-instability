#!/bin/bash
# bootstrap_vm.sh — run ON the VM (as ubuntu) once after creation.
# Clones the repo at the given commit, installs uv + Python 3.12, uv sync --frozen, runs the tests,
# records platform/CPU/library versions to results/summary/cpouta/platform_<host>.json.
set -euo pipefail
COMMIT=${1:?commit sha}
sudo apt-get -y -q install tmux libgomp1  # libgomp1: OpenMP runtime needed by lightgbm, not in the base image
[ -d ~/explanation-instability ] || git clone -q https://github.com/KADOUMAAbdelhak/explanation-instability.git ~/explanation-instability
cd ~/explanation-instability && git fetch -q && git checkout -q "$COMMIT"
command -v uv >/dev/null || [ -x ~/.local/bin/uv ] || curl -LsSf https://astral.sh/uv/install.sh | sh
source scripts/cpouta/env_vm.sh
uv python install 3.12
uv sync --frozen
. "$UV_PROJECT_ENVIRONMENT/bin/activate"
(python -m pytest -q -p no:cacheprovider 2>&1 || true) | tail -4 | tee "$EI_ARTIFACTS/pytest_bootstrap.txt"
python scripts/cpouta/platform_info.py
