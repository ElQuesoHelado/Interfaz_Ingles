#!/usr/bin/env python3
"""Local app + Ollama bridge. Run python3 start.py; no pip dependencies."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from llm.tutor import messages_for, modelfile

ROOT = Path(__file__).resolve().parent
OLLAMA = 'http://127.0.0.1:11434'
MODEL = 'lingua-qwen3:1.7b'
LOCAL_ENV = {**os.environ, 'OLLAMA_HOST': '127.0.0.1:11434'}
LOCK = threading.Lock()
SETUP = {'state': 'idle', 'detail': 'Qwen3 opcional · selecciona Qwen3 local para prepararlo.'}
SETUP_LOCK = threading.Lock()
SETUP_THREAD = None


def start_model_setup():
    global SETUP_THREAD
    with SETUP_LOCK:
        if SETUP_THREAD is None or not SETUP_THREAD.is_alive():
            SETUP.update(state='checking', detail='Comprobando el modelo local…')
            SETUP_THREAD = threading.Thread(target=prepare_model, daemon=True)
            SETUP_THREAD.start()
        return dict(SETUP)


def ollama(path, data=None, timeout=8):
    request = Request(OLLAMA + path, data=None if data is None else json.dumps(data).encode(), headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=timeout) as response:
        return json.load(response)


def prepare_model():
    process = None
    log = None
    try:
        if not shutil.which('ollama'):
            raise RuntimeError('Instala Ollama desde https://ollama.com/download y reinicia este servidor.')
        try:
            ollama('/api/tags')
        except (OSError, URLError):
            SETUP.update(state='starting', detail='Iniciando Ollama local…')
            log = (ROOT / 'llm/ollama.log').open('a')
            process = subprocess.Popen(['ollama', 'serve'], stdout=log, stderr=log, env=LOCAL_ENV)
            for _ in range(40):
                time.sleep(.5)
                try:
                    ollama('/api/tags')
                    break
                except (OSError, URLError):
                    if process.poll() is not None:
                        raise RuntimeError('Ollama no pudo iniciar. Consulta llm/ollama.log.')
            else:
                raise RuntimeError('Ollama no responde en 127.0.0.1:11434.')
        tags = ollama('/api/tags').get('models', [])
        if not any(m.get('name') == 'qwen3:1.7b' for m in tags):
            SETUP.update(state='downloading', detail='Descargando Qwen3 1.7B (~1,4 GB). El avance aparece en la terminal.')
            subprocess.run(['ollama', 'pull', 'qwen3:1.7b'], check=True, env=LOCAL_ENV)
        SETUP.update(state='configuring', detail='Configurando el tutor con los ejemplos de Lingua IA…')
        path = ROOT / 'llm/Modelfile'
        path.write_text(modelfile())
        subprocess.run(['ollama', 'create', MODEL, '-f', str(path)], check=True, env=LOCAL_ENV)
        SETUP.update(state='ready', detail='Qwen3 1.7B listo · ejemplos y reglas del tutor configurados.')
        print(SETUP['detail'], flush=True)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        SETUP.update(state='error', detail=str(error))
        print('Modelo local: ' + str(error), flush=True)
    finally:
        if log:
            log.close()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header('Permissions-Policy', 'camera=(self), microphone=()')
        self.send_header('X-Content-Type-Options', 'nosniff')
        super().end_headers()

    def reply(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/api/health':
            try:
                available = any(m.get('name') == MODEL for m in ollama('/api/tags', timeout=2).get('models', []))
            except (OSError, URLError, ValueError):
                available = False
            return self.reply(200, {'model': MODEL, 'ready': available, **SETUP})
        return super().do_GET()

    def do_POST(self):
        if self.path not in ('/api/chat', '/api/model/prepare'):
            return self.reply(404, {'error': 'Ruta no encontrada.'})
        # Do not allow another website to use the local inference endpoint.
        origin = self.headers.get('Origin')
        if origin and origin not in (f'http://localhost:{self.server.server_port}', f'http://127.0.0.1:{self.server.server_port}'):
            return self.reply(403, {'error': 'Origen no permitido.'})
        if self.path == '/api/model/prepare':
            return self.reply(202, start_model_setup())
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length <= 0 or length > 100_000:
                return self.reply(413, {'error': 'La consulta supera el tamaño permitido.'})
            if self.headers.get_content_type() != 'application/json':
                return self.reply(415, {'error': 'Se requiere JSON.'})
            body = json.loads(self.rfile.read(length))
            history = body.get('messages')
            context = body.get('context', {})
            if not isinstance(history, list) or not history or len(history) > 24 or not isinstance(context, dict):
                raise ValueError()
            if any(not isinstance(m, dict) or m.get('role') not in ('user', 'assistant') or not isinstance(m.get('content'), str) or len(m['content']) > 12000 for m in history):
                raise ValueError()
            if history[-1]['role'] != 'user':
                raise ValueError()
        except (ValueError, TypeError, AttributeError):
            return self.reply(400, {'error': 'Consulta no válida.'})
        if not LOCK.acquire(blocking=False):
            return self.reply(429, {'error': 'El tutor está respondiendo otra consulta. Espera y vuelve a intentar.'})
        try:
            answer = ollama('/api/chat', {'model': MODEL, 'messages': messages_for(history, context), 'stream': False, 'think': False, 'options': {'temperature': .35, 'num_ctx': 4096, 'num_predict': 400}}, timeout=240)
            text = answer.get('message', {}).get('content', '').strip()
            if not text:
                raise ValueError('El modelo no devolvió texto. Vuelve a intentar.')
            return self.reply(200, {'text': text, 'model': MODEL})
        except HTTPError as error:
            return self.reply(503, {'error': 'El modelo no está disponible. ' + SETUP['detail'] if error.code == 404 else 'Ollama rechazó la consulta. Revisa la terminal.'})
        except (OSError, URLError):
            return self.reply(503, {'error': 'No se pudo obtener respuesta de Ollama. Comprueba que esté activo y vuelve a intentar.'})
        except ValueError as error:
            return self.reply(502, {'error': str(error)})
        finally:
            LOCK.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8005)
    parser.add_argument('--no-setup', action='store_true', help='Usar una instalación ya configurada de Ollama.')
    parser.add_argument('--prepare-model', action='store_true', help='Preparar Qwen3 al arrancar; por defecto solo se prepara al elegirlo en la interfaz.')
    args = parser.parse_args()
    try:
        server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    except OSError as error:
        print(f'No se pudo abrir el servidor local en el puerto {args.port}: {error}.', file=sys.stderr)
        return 1
    if args.prepare_model and not args.no_setup:
        start_model_setup()
    print(f'Lingua IA: http://localhost:{args.port} · Ctrl+C para cerrar', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    sys.exit(main())
