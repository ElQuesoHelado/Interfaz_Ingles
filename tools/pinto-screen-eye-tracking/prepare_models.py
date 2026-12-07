"""Download and verify the two official models; never imports a camera API."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request

ROOT=Path(__file__).resolve().parent
MANIFEST=json.loads((ROOT/"manifest.json").read_text())
UPSTREAM=ROOT/".runtime/upstream"


def verify(path,item):
    return path.is_file() and path.stat().st_size==item["bytes"] and hashlib.sha256(path.read_bytes()).hexdigest()==item["sha256"]


def main():
    parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true");args=parser.parse_args()
    revision=subprocess.check_output(["git","-C",str(UPSTREAM),"rev-parse","HEAD"],text=True).strip()
    if revision!=MANIFEST["commit"]:raise SystemExit("La revisión PINTO no coincide con manifest.json.")
    changed=subprocess.check_output(["git","-C",str(UPSTREAM),"status","--porcelain","--untracked-files=no"],text=True)
    if changed.strip():raise SystemExit("El código original PINTO tiene cambios locales; no se sobrescribirá.")
    directory=UPSTREAM/"public/models"
    if not args.check:directory.mkdir(parents=True,exist_ok=True)
    for name,item in MANIFEST["models"].items():
        path=directory/name
        if not verify(path,item):
            if args.check:raise SystemExit(f"Modelo ausente o hash incorrecto: {name}. Ejecuta setup.sh.")
            temporary=path.with_suffix(".download")
            try:
                print(f"Descargando modelo oficial: {name}",flush=True)
                urllib.request.urlretrieve(f"https://github.com/PINTO0309/screen-eye-tracking/releases/download/onnx/{name}",temporary)
                if not verify(temporary,item):raise ValueError(f"El hash del modelo {name} no coincide.")
                temporary.replace(path)
            finally:temporary.unlink(missing_ok=True)
    for name in ("dist/index.html","node_modules/electron/dist/electron"):
        if args.check and not (UPSTREAM/name).is_file():raise SystemExit(f"Falta {name}. Ejecuta setup.sh.")
    print("PINTO: revisión y modelos verificados. Cámara apagada.")


if __name__=="__main__":main()
