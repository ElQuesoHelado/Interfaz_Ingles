#!/usr/bin/env python3
"""Read or replay an explicitly exported diagnostic. No camera, GUI or profiles."""
import argparse
import json
import os
import sys
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"

from lingua_gaze.replay import compare_diagnostic, format_comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("diagnostic", type=Path, help="JSON exportado por el tracker")
    parser.add_argument("--summary-only", action="store_true", help="Consultar el resultado sin reajustar")
    parser.add_argument("--current-filter", action="store_true", help="Comparar el filtro vigente usando solo el entrenamiento; no aprueba perfiles")
    parser.add_argument("--output", type=Path, help="Guardar la comparación numérica en otro JSON")
    args = parser.parse_args()
    try:
        if args.output and args.output.resolve() == args.diagnostic.resolve():
            raise ValueError("La salida debe ser distinta del diagnóstico original.")
        data = json.loads(args.diagnostic.read_text())
        def progress(current, total):
            print(f"\rComparando {current}/{total} candidatos…", end="", file=sys.stderr, flush=True)
            if current == total:
                print(file=sys.stderr)
        result = compare_diagnostic(data, summary_only=args.summary_only, progress=progress, current_filter=args.current_filter)
        print(format_comparison(result))
        if args.output:
            # Export only when explicitly requested; keep the source untouched.
            descriptor = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "w") as output:
                json.dump(result, output, ensure_ascii=False, allow_nan=False, indent=2)
                output.write("\n")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"No se pudo comparar el diagnóstico: {exc}\n")


if __name__ == "__main__":
    main()
