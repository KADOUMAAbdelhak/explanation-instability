# env.sh — source this at the start of every session:  source /Volumes/SAMSUNG/explanation-instability/env.sh
# Redirects every cache, temp dir and the Python environment to the external SSD.
# Refuses to proceed if the SSD is not mounted (never fall back to the internal disk).

EI_VOLUME="/Volumes/SAMSUNG"
EI_ROOT="$EI_VOLUME/explanation-instability"

if ! mount | grep -q " on $EI_VOLUME "; then
  echo "ERROR: $EI_VOLUME is not mounted. Stop; do not fall back to the internal disk." >&2
  return 1 2>/dev/null || exit 1
fi
if [ ! -w "$EI_ROOT" ]; then
  echo "ERROR: $EI_ROOT is not writable." >&2
  return 1 2>/dev/null || exit 1
fi

export EI_ROOT
export EI_DATA="$EI_ROOT/data"            # raw (read-only) + processed data; gitignored
export EI_ARTIFACTS="$EI_ROOT/artifacts"  # model weights, attributions, run outputs; gitignored
export EI_CACHE="$EI_ROOT/.cache"

# Python toolchain (uv-managed interpreter + venv on the SSD)
export UV_CACHE_DIR="$EI_CACHE/uv"
export UV_PYTHON_INSTALL_DIR="$EI_ROOT/.python"
export UV_PYTHON_BIN_DIR="$EI_ROOT/.python/bin"     # keep uv shims off ~/.local/bin
export UV_PROJECT_ENVIRONMENT="$EI_ROOT/.venv"
export UV_PYTHON_PREFERENCE="only-managed"
export UV_LINK_MODE="copy"                # cache and venv are on the same volume, but be explicit
export PIP_CACHE_DIR="$EI_CACHE/pip"
export PYTHONPYCACHEPREFIX="$EI_CACHE/pycache"

# ML library caches
export HF_HOME="$EI_CACHE/huggingface"
export HF_HUB_DISABLE_TELEMETRY=1
export TORCH_HOME="$EI_CACHE/torch"
export XDG_CACHE_HOME="$EI_CACHE/xdg"
export MPLCONFIGDIR="$EI_CACHE/matplotlib"
export NUMBA_CACHE_DIR="$EI_CACHE/numba"
export TMPDIR="$EI_CACHE/tmp/"
export PYTORCH_ENABLE_MPS_FALLBACK=0      # fail loudly if an op is unsupported on MPS

mkdir -p "$EI_DATA" "$EI_ARTIFACTS" "$UV_CACHE_DIR" "$UV_PYTHON_INSTALL_DIR" "$PIP_CACHE_DIR" \
         "$PYTHONPYCACHEPREFIX" "$HF_HOME" "$TORCH_HOME" "$XDG_CACHE_HOME" "$MPLCONFIGDIR" \
         "$NUMBA_CACHE_DIR" "$TMPDIR"

if [ -f "$EI_ROOT/.venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  . "$EI_ROOT/.venv/bin/activate"
fi
