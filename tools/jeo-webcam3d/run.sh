#!/usr/bin/env bash
set -euo pipefail
jeo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -x "$jeo_root/.venv/bin/python" ]]; then
  printf 'Primero ejecuta: bash %s/setup.sh\n' "$jeo_root" >&2
  exit 1
fi
export MPLCONFIGDIR="$jeo_root/.runtime/matplotlib"
export XDG_CACHE_HOME="$jeo_root/.runtime/cache"
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
# OpenCV's PyPI wheel supplies the xcb plugin; Niri/KDE provide XWayland.
export QT_QPA_PLATFORM=xcb
exec "$jeo_root/.venv/bin/python" -u "$jeo_root/launch.py" "$@"
