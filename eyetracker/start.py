#!/usr/bin/env python3
"""Serve the local eye tracker using Python's standard library only."""
# SPDX-License-Identifier: GPL-3.0-or-later
import argparse
import functools
import http.server
from pathlib import Path
import threading
import webbrowser

ROOT = Path(__file__).resolve().parent


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        '.js': 'text/javascript',
        '.wasm': 'application/wasm',
        '.json': 'application/json',
    }

    def end_headers(self):
        self.send_header('Permissions-Policy', 'camera=(self), microphone=()')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description='Mirada: eye tracker local con webcam')
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--no-browser', action='store_true', help='No abrir el navegador automáticamente')
    args = parser.parse_args()
    handler = functools.partial(LocalHandler, directory=str(ROOT))
    try:
        server = http.server.ThreadingHTTPServer(('127.0.0.1', args.port), handler)
    except OSError as error:
        parser.exit(1, f'No se pudo abrir el servidor: {error}.\n'
                    'Si el puerto está ocupado, prueba --port 8001. Si indica permiso denegado, '
                    'ejecuta este comando en tu terminal local.\n')
    url = f'http://localhost:{server.server_port}'
    print(f'\nMirada Lab: {url}\n', flush=True)
    if not (ROOT / 'vendor/ready.json').exists():
        print('La biblioteca y el modelo se cargarán desde internet al comenzar.\n'
              'Para uso sin conexión, ejecuta antes: python3 setup_vendor.py\n', flush=True)
    print('Pulsa Ctrl+C para cerrar el servidor.', flush=True)
    if not args.no_browser:
        timer = threading.Timer(.5, webbrowser.open, args=(url,))
        timer.daemon = True
        timer.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nServidor detenido.')
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
