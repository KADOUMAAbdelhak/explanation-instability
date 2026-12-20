# env_vm.sh — cPouta counterpart of env.sh. Source on the VM before any Python/uv command:
#   source ~/explanation-instability/scripts/cpouta/env_vm.sh
# Everything (venv, caches, data, artifacts) lives on the VM's own disk under $HOME.
export EI_ROOT="$HOME/explanation-instability"
export EI_DATA="$HOME/ei_data"            # processed inputs copied from the SSD (never raw data)
export EI_ARTIFACTS="$HOME/ei_artifacts"  # run outputs; synced back with sync_back.sh
export EI_CACHE="$HOME/.ei_cache"
export UV_CACHE_DIR="$EI_CACHE/uv"
export UV_PYTHON_INSTALL_DIR="$HOME/.ei_python"
export UV_PROJECT_ENVIRONMENT="$EI_ROOT/.venv"
export UV_PYTHON_PREFERENCE="only-managed"
export PYTHONPYCACHEPREFIX="$EI_CACHE/pycache"
export HF_HOME="$EI_CACHE/huggingface" HF_HUB_DISABLE_TELEMETRY=1
export TORCH_HOME="$EI_CACHE/torch" XDG_CACHE_HOME="$EI_CACHE/xdg" MPLCONFIGDIR="$EI_CACHE/matplotlib"
export NUMBA_CACHE_DIR="$EI_CACHE/numba" TMPDIR="$EI_CACHE/tmp/"
export PATH="$HOME/.local/bin:$PATH"
# Flavor name from the OpenStack (EC2-compatible) metadata service, recorded in every run's metadata.
export EI_FLAVOR="${EI_FLAVOR:-$(curl -s --max-time 3 http://169.254.169.254/latest/meta-data/instance-type 2>/dev/null)}"
mkdir -p "$EI_DATA" "$EI_ARTIFACTS" "$UV_CACHE_DIR" "$PYTHONPYCACHEPREFIX" "$HF_HOME" "$TORCH_HOME" \
         "$XDG_CACHE_HOME" "$MPLCONFIGDIR" "$NUMBA_CACHE_DIR" "$TMPDIR"
[ -f "$EI_ROOT/.venv/bin/activate" ] && . "$EI_ROOT/.venv/bin/activate"
cd "$EI_ROOT"
