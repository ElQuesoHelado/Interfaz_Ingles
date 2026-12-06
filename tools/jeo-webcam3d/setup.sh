#!/usr/bin/env bash
set -euo pipefail
jeo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export UV_PYTHON_INSTALL_DIR="$jeo_root/.runtime/python"
export UV_PYTHON_BIN_DIR="$jeo_root/.runtime/bin"
export UV_CACHE_DIR="$jeo_root/.runtime/cache"
export UV_HTTP_TIMEOUT=180
export UV_NATIVE_TLS=true
export PIP_CACHE_DIR="$jeo_root/.runtime/pip-cache"
mkdir -p "$jeo_root/.runtime"
jeo_uv="$jeo_root/../gaze-desktop/.runtime/bootstrap/bin/uv"
if [[ ! -x "$jeo_uv" ]]; then
  if [[ ! -x "$jeo_root/.runtime/bootstrap/bin/uv" ]]; then
    python3 -m venv "$jeo_root/.runtime/bootstrap"
    "$jeo_root/.runtime/bootstrap/bin/python" -m pip install 'uv==0.9.13'
  fi
  jeo_uv="$jeo_root/.runtime/bootstrap/bin/uv"
fi
jeo_revision=b1fbb6627315f8be4d57ca6487d763c095f478c7
jeo_clone="$jeo_root/.runtime/EyeTracker"
if [[ ! -d "$jeo_clone/.git" ]]; then
  git clone --depth 1 --filter=blob:none --sparse https://github.com/JEOresearch/EyeTracker.git "$jeo_clone"
fi
if [[ "$(git -C "$jeo_clone" rev-parse HEAD)" != "$jeo_revision" ]]; then
  git -C "$jeo_clone" fetch --depth 1 origin "$jeo_revision"
  git -C "$jeo_clone" checkout --detach "$jeo_revision"
fi
git -C "$jeo_clone" sparse-checkout set Webcam3DTracker
jeo_python="$jeo_root/../gaze-desktop/.runtime/python/cpython-3.11.14-linux-x86_64-gnu/bin/python3"
if [[ ! -x "$jeo_python" ]]; then
  "$jeo_uv" python install 3.11.14
  jeo_python="$jeo_root/.runtime/python/cpython-3.11.14-linux-x86_64-gnu/bin/python3"
fi
if [[ ! -x "$jeo_root/.venv/bin/python" ]]; then
  "$jeo_uv" venv --python "$jeo_python" "$jeo_root/.venv"
fi
"$jeo_uv" pip install --python "$jeo_root/.venv/bin/python" -r "$jeo_root/requirements.lock"
bash "$jeo_root/run.sh" --check
printf '\nListo. Ejecuta: bash %s/run.sh\n' "$jeo_root"
