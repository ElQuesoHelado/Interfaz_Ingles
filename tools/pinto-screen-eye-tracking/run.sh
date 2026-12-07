#!/usr/bin/env bash
set -euo pipefail
pinto_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ "${1:-}" == --check ]]; then
  exec python3 "$pinto_root/prepare_models.py" --check
fi
pinto_diagonal=""; pinto_camera=0; pinto_screen=0; pinto_fov=90
while (( $# )); do
  case "$1" in
    --diagonal|--camera|--screen|--camera-fov)
      if (( $#<2 )); then printf 'Falta valor para %s\n' "$1" >&2; exit 2; fi
      case "$1" in
        --diagonal) pinto_diagonal="$2";;
        --camera) pinto_camera="$2";;
        --screen) pinto_screen="$2";;
        --camera-fov) pinto_fov="$2";;
      esac
      shift 2;;
    *) printf 'Uso: bash run.sh --diagonal 14|15.6 [--camera 0] [--screen 0] [--camera-fov grados]\n' >&2; exit 2;;
  esac
done
python3 - "$pinto_diagonal" "$pinto_fov" "$pinto_camera" "$pinto_screen" <<'PY'
import math,sys
try:
    diagonal,fov=map(float,sys.argv[1:3])
    assert all(math.isfinite(v) for v in (diagonal,fov)) and 5<=diagonal<=100 and 0<fov<180
    assert all(int(v)>=0 for v in sys.argv[3:])
except (ValueError,AssertionError):
    raise SystemExit('Indica la diagonal real (14 o 15.6), FOV válido e índices de cámara/pantalla no negativos.')
PY
python3 "$pinto_root/prepare_models.py" --check
# A new empty session prevents silent reuse of somebody else's calibration.
pinto_session="$(mktemp -d "$pinto_root/.runtime/session-XXXXXX")"
export NODE_ENV=production
printf 'PINTO experimental SIN CALIBRAR. Usa su control de salida o cierra la aplicación.\n'
printf 'Webcam centrada arriba; FOV supuesto: %s grados. Cierra el otro tracker antes.\n' "$pinto_fov"
cd "$pinto_root/.runtime/upstream"
exec node_modules/.bin/electron . --ozone-platform=x11 --runtime onnxweb \
  --detector retinaface --display-size-inch "$pinto_diagonal" --display-index "$pinto_screen" \
  --camera "$pinto_camera" --camera-resolution 720p --camera-fov "$pinto_fov" \
  --gaze-projection-mode binocular-screen --web-inference-worker dedicated \
  --calibration-file "$pinto_session/unused-calibration.json"
