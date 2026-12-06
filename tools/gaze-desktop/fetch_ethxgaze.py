#!/usr/bin/env python3
"""Download pinned public inference assets during setup, never during capture."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "vendor/ethxgaze"
REPOSITORY = "hysts/ptgaze-eth-xgaze-resnet18"


def request(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Lingua-IHC-local-tracker"}), timeout=90)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pin", action="store_true", help="Maintainer: create the initial revision/hash manifest")
    args = parser.parse_args()
    DEST.mkdir(exist_ok=True)
    manifest_path = DEST / "manifest.json"
    if args.pin:
        if manifest_path.exists():
            parser.error("El manifiesto ya existe; no se sobrescribe una revisión fijada.")
        with request(f"https://huggingface.co/api/models/{REPOSITORY}?blobs=true") as response:
            metadata = json.load(response)
        revision = metadata["sha"]
        model = next(f for f in metadata["siblings"] if f["rfilename"] == "model.safetensors")
        assets = [dict(file="model.safetensors", url=f"https://huggingface.co/{REPOSITORY}/resolve/{revision}/model.safetensors",
                       sha256=model["lfs"]["sha256"]),
                  dict(file="LICENSE", url=f"https://huggingface.co/{REPOSITORY}/resolve/{revision}/LICENSE"),
                  dict(file="face_landmarker.task", url="https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task")]
        manifest = dict(repository=f"https://huggingface.co/{REPOSITORY}", revision=revision,
                        architecture="resnet18", license="MIT; preserve model card dataset-use note", assets=assets)
    else:
        manifest = json.loads(manifest_path.read_text())
    for asset in manifest["assets"]:
        path = DEST / asset["file"]
        if path.exists() and asset.get("sha256") and digest(path) == asset["sha256"]:
            print(f"Verificado: {path.name}", flush=True)
            continue
        temp = path.with_suffix(path.suffix + ".download")
        print(f"Descargando: {path.name}", flush=True)
        try:
            with request(asset["url"]) as response, temp.open("wb") as output:
                while block := response.read(1024 * 1024):
                    output.write(block)
            actual = digest(temp)
            if asset.get("sha256") and actual != asset["sha256"]:
                raise ValueError(f"SHA-256 incorrecto: {path.name}")
            asset["sha256"] = actual
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
    if args.pin:
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print("ETH-XGaze y FaceLandmarker disponibles localmente.")


if __name__ == "__main__":
    main()
