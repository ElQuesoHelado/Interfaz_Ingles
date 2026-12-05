#!/usr/bin/env python3
"""Download the pinned upstream browser bundle, model and license for offline use."""
# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import json
from pathlib import Path
import tempfile
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent


def resources(config):
    pairs = [(config['script'], 'webgazer.js'), ('LICENSE.md', 'LICENSE-WebGazer.md')]
    pairs.extend((f"{config['models']}/{name}", f'mediapipe/face_mesh/{name}') for name in config['modelFiles'])
    return pairs


def main():
    config = json.loads((ROOT / 'dependencies.json').read_text())
    base = f"https://raw.githubusercontent.com/{config['repository']}/{config['commit']}"
    vendor = ROOT / 'vendor'
    # Complete the download in staging before replacing any installed assets.
    try:
        with tempfile.TemporaryDirectory(prefix='.vendor-download-', dir=ROOT) as staging:
            staged = Path(staging)
            hashes = {}
            for source, destination in resources(config):
                print(f'Descargando {destination}...', flush=True)
                request = urllib.request.Request(f'{base}/{source}', headers={'User-Agent': 'Mirada-IHC-local-setup'})
                with urllib.request.urlopen(request, timeout=90) as response:
                    data = response.read()
                if not data and not destination.endswith('.data'):
                    raise ValueError(f'Archivo vacío: {source}')
                target = staged / destination
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                hashes[destination] = hashlib.sha256(data).hexdigest()
            vendor.mkdir(exist_ok=True)
            (vendor / 'ready.json').unlink(missing_ok=True)
            for _, destination in resources(config):
                target = vendor / destination
                target.parent.mkdir(parents=True, exist_ok=True)
                (staged / destination).replace(target)
            (vendor / 'ready.json').write_text(json.dumps({'commit': config['commit'], 'sha256': hashes}, indent=2)+'\n')
    except (OSError, ValueError, urllib.error.URLError) as error:
        raise SystemExit(f'No se pudo completar la descarga: {error}\nComprueba internet y vuelve a ejecutar python3 setup_vendor.py.') from error
    print('\nRecursos listos. Ya puedes ejecutar python3 start.py sin conexión.')


if __name__ == '__main__':
    main()
