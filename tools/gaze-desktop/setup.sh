#!/usr/bin/env bash
set -euo pipefail
gaze_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
gaze_backend=gazefollower
if [[ $# -gt 0 ]]; then
  if [[ $# -eq 2 && "$1" == --backend && "$2" == ethxgaze ]]; then
    gaze_backend=ethxgaze
  elif [[ $# -ne 2 || "$1" != --backend || "$2" != gazefollower ]]; then
    printf 'Uso: bash setup.sh [--backend gazefollower|ethxgaze]\n' >&2
    exit 2
  fi
fi
export UV_PYTHON_INSTALL_DIR="$gaze_root/.runtime/python"
export UV_PYTHON_BIN_DIR="$gaze_root/.runtime/bin"
export UV_CACHE_DIR="$gaze_root/.runtime/cache"
export UV_HTTP_TIMEOUT=180
export UV_NATIVE_TLS=true
export PIP_CACHE_DIR="$gaze_root/.runtime/pip-cache"
mkdir -p "$gaze_root/.runtime"
if [[ ! -x "$gaze_root/.runtime/bootstrap/bin/uv" ]]; then
  python3 -m venv "$gaze_root/.runtime/bootstrap"
  "$gaze_root/.runtime/bootstrap/bin/python" -m pip install 'uv==0.9.13'
fi
gaze_uv="$gaze_root/.runtime/bootstrap/bin/uv"
"$gaze_uv" python install 3.11.14
export MPLCONFIGDIR="$gaze_root/.runtime/matplotlib"
if [[ "$gaze_backend" == gazefollower ]]; then
  if [[ ! -x "$gaze_root/.venv-reference/bin/python" ]]; then
    "$gaze_uv" venv --python 3.11.14 "$gaze_root/.venv-reference"
  fi
  "$gaze_uv" pip install --python "$gaze_root/.venv-reference/bin/python" -r "$gaze_root/requirements-reference.lock"
  "$gaze_root/.venv-reference/bin/python" "$gaze_root/fix_mnn_stack.py"
  "$gaze_root/.venv-reference/bin/python" "$gaze_root/engine.py" --self-test --backend gazefollower
else
  if [[ ! -x "$gaze_root/.venv/bin/python" ]]; then
    "$gaze_uv" venv --python 3.11.14 "$gaze_root/.venv"
  fi
  "$gaze_uv" pip install --python "$gaze_root/.venv/bin/python" --index https://download.pytorch.org/whl/cpu --index https://pypi.org/simple --index-strategy unsafe-best-match -r "$gaze_root/requirements.lock"
  "$gaze_root/.venv/bin/python" "$gaze_root/fetch_ethxgaze.py"
  "$gaze_root/.venv/bin/python" "$gaze_root/engine.py" --self-test --backend ethxgaze
fi
python3 "$gaze_root/setup_platform.py"
export LD_LIBRARY_PATH="$gaze_root/.runtime/platform/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export GI_TYPELIB_PATH="$gaze_root/.runtime/platform/usr/lib/girepository-1.0${GI_TYPELIB_PATH:+:$GI_TYPELIB_PATH}"
python3 "$gaze_root/desktop.py" --diagnose --backend "$gaze_backend"
printf '\nListo. Iniciar: bash %s/run.sh --backend %s\n' "$gaze_root" "$gaze_backend"
