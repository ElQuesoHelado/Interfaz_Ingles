#!/usr/bin/env bash
set -euo pipefail
gaze_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MPLCONFIGDIR="$gaze_root/.runtime/matplotlib"
cd "$gaze_root"
if [[ "${1:-gazefollower}" == ethxgaze ]]; then
  .venv/bin/python -m unittest discover -s tests -v
  .venv/bin/python engine.py --self-test --backend ethxgaze
else
  .venv-reference/bin/python -m unittest discover -s tests_reference -v
  .venv-reference/bin/python -m unittest discover -s tests -p test_interview.py -v
  .venv-reference/bin/python engine.py --self-test --backend gazefollower
fi
