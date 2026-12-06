#!/usr/bin/env bash
set -euo pipefail
gaze_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
gaze_backend=gazefollower
gaze_next=false
for gaze_arg in "$@"; do
  if $gaze_next; then gaze_backend="$gaze_arg"; gaze_next=false; fi
  case "$gaze_arg" in
    --backend) gaze_next=true ;;
    --backend=*) gaze_backend="${gaze_arg#--backend=}" ;;
  esac
done
case "$gaze_backend" in
  gazefollower) gaze_python="$gaze_root/.venv-reference/bin/python" ;;
  ethxgaze) gaze_python="$gaze_root/.venv/bin/python" ;;
  *) printf 'Motor desconocido: %s\n' "$gaze_backend" >&2; exit 2 ;;
esac
if [[ ! -x "$gaze_python" ]]; then
  printf 'Primero ejecuta: bash %s/setup.sh --backend %s\n' "$gaze_root" "$gaze_backend" >&2
  exit 1
fi
export HF_HUB_OFFLINE=1
export MPLCONFIGDIR="$gaze_root/.runtime/matplotlib"
if [[ "$gaze_backend" == gazefollower ]]; then
  gaze_check='import MNN, mediapipe, numpy; assert mediapipe.__version__ == "0.10.21" and numpy.__version__ == "1.26.4"'
else
  gaze_check='import torch, mediapipe; assert torch.__version__ == "2.7.1+cpu" and mediapipe.__version__ == "0.10.30"'
fi
if ! "$gaze_python" -c "$gaze_check" >/dev/null 2>&1; then
  printf 'Actualiza el motor: bash %s/setup.sh --backend %s\n' "$gaze_root" "$gaze_backend" >&2
  exit 1
fi
export LD_LIBRARY_PATH="$gaze_root/.runtime/platform/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export GI_TYPELIB_PATH="$gaze_root/.runtime/platform/usr/lib/girepository-1.0${GI_TYPELIB_PATH:+:$GI_TYPELIB_PATH}"
exec python3 "$gaze_root/desktop.py" "$@"
