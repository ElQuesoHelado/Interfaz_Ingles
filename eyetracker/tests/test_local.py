"""Standard-library tests; no network, camera, or listening socket required."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


server_module = load_module('start')
installer = load_module('setup_vendor')


class Request:
    def __init__(self, path):
        self.rfile = io.BytesIO(f'GET {path} HTTP/1.0\r\nHost: localhost\r\n\r\n'.encode())
        self.output = bytearray()

    def makefile(self, mode, *args):
        return self.rfile

    def sendall(self, data):
        self.output.extend(data)


class LocalTests(unittest.TestCase):
    def test_server_serves_application_and_camera_policy(self):
        for path, content_type in [('/', b'text/html'), ('/app.js', b'text/javascript'), ('/dependencies.json', b'application/json')]:
            request = Request(path)
            server = types.SimpleNamespace(server_name='localhost', server_port=8000)
            with patch.object(server_module.LocalHandler, 'log_message'):
                server_module.LocalHandler(request, ('127.0.0.1', 1234), server, directory=str(ROOT))
            self.assertIn(b'200 OK', request.output)
            self.assertIn(content_type, request.output)
            self.assertIn(b'Permissions-Policy: camera=(self), microphone=()', request.output)

    def test_wasm_mime_type(self):
        self.assertEqual(server_module.LocalHandler.extensions_map['.wasm'], 'application/wasm')

    def test_vendor_install_manifest_and_files(self):
        config = json.loads((ROOT / 'dependencies.json').read_text())
        payload = b'test resource'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'dependencies.json').write_text(json.dumps(config))
            with patch.object(installer, 'ROOT', root), patch.object(installer.urllib.request, 'urlopen', side_effect=lambda *a, **k: io.BytesIO(payload)), patch('builtins.print'):
                installer.main()
            manifest = json.loads((root / 'vendor/ready.json').read_text())
            self.assertEqual(manifest['commit'], config['commit'])
            for _, destination in installer.resources(config):
                self.assertEqual((root / 'vendor' / destination).read_bytes(), payload)
                self.assertEqual(manifest['sha256'][destination], hashlib.sha256(payload).hexdigest())

    def test_failed_download_preserves_existing_installation(self):
        config = json.loads((ROOT / 'dependencies.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'dependencies.json').write_text(json.dumps(config))
            (root / 'vendor').mkdir()
            (root / 'vendor/ready.json').write_text('previous installation')
            with patch.object(installer, 'ROOT', root), patch.object(installer.urllib.request, 'urlopen', side_effect=OSError('offline')), patch('builtins.print'):
                with self.assertRaises(SystemExit):
                    installer.main()
            self.assertEqual((root / 'vendor/ready.json').read_text(), 'previous installation')
            self.assertEqual(list(root.glob('.vendor-download-*')), [])


if __name__ == '__main__':
    unittest.main()
