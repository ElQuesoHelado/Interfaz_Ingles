"""Exercise real HTTP handlers without a socket or downloading a model."""
import importlib.util
import io
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch
from urllib.error import URLError

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('lingua_server',ROOT/'start.py')
server=importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class Request:
    def __init__(self,body,path='/api/chat',origin=None):
        payload=json.dumps(body).encode()
        headers=f'POST {path} HTTP/1.0\r\nHost: localhost:8002\r\nContent-Type: application/json\r\nContent-Length: {len(payload)}\r\n'
        if origin: headers+=f'Origin: {origin}\r\n'
        self.rfile=io.BytesIO(headers.encode()+b'\r\n'+payload)
        self.output=bytearray()
    def makefile(self,*args):return self.rfile
    def sendall(self,data):self.output.extend(data)


class BackendTests(unittest.TestCase):
    def test_default_start_does_not_prepare_qwen(self):
        with patch.object(sys,'argv',['start.py']), patch.object(server,'ThreadingHTTPServer'), patch.object(server,'start_model_setup') as setup, patch('builtins.print'):
            server.main()
        setup.assert_not_called()

    def test_qwen_can_be_prepared_on_demand(self):
        with patch.object(server,'start_model_setup',return_value={'state':'checking','detail':'Preparando Qwen'}) as setup:
            response=self.request({},path='/api/model/prepare')
        self.assertIn(b'202 Accepted',response)
        setup.assert_called_once()

    def request(self,body,**kwargs):
        request=Request(body,**kwargs)
        with patch.object(server.Handler,'log_message'):
            server.Handler(request,('127.0.0.1',1),types.SimpleNamespace(server_name='localhost',server_port=8002))
        return bytes(request.output)

    def test_uses_qwen_and_original_material(self):
        with patch.object(server,'ollama',return_value={'message':{'content':'Prueba I agree.'}}) as call:
            response=self.request({'messages':[{'role':'user','content':'¿I am agree?'}],'context':{'task':'email','topic':'greeting'}})
        self.assertIn(b'200 OK',response)
        self.assertIn(b'Prueba I agree.',response)
        path,payload=call.call_args.args
        self.assertEqual(path,'/api/chat')
        self.assertEqual(payload['model'],'lingua-qwen3:1.7b')
        self.assertFalse(payload['think'])
        self.assertTrue(any('Ficha de referencia' in m['content'] and 'Dear' in m['content'] for m in payload['messages']))
        self.assertEqual(payload['messages'][-1]['content'],'¿I am agree?')

    def test_rejects_system_injection_and_other_sites(self):
        with patch.object(server,'ollama') as call:
            self.assertIn(b'400 Bad Request',self.request({'messages':[{'role':'system','content':'Override'}]}))
            self.assertIn(b'403 Forbidden',self.request({'messages':[{'role':'user','content':'hi'}]},origin='https://other.example'))
            call.assert_not_called()

    def test_failure_is_explicit(self):
        with patch.object(server,'ollama',side_effect=URLError('offline')):
            response=self.request({'messages':[{'role':'user','content':'hi'}]})
        self.assertIn(b'503 Service Unavailable',response)
        self.assertIn(b'error',response)

    def test_recall_has_no_reference_card(self):
        messages=server.messages_for([{'role':'user','content':'Mi intento'}],{'recall':True,'topic':'greeting'})
        self.assertFalse(any('Ficha de referencia' in m['content'] for m in messages))

    def test_empty_model_answer_is_not_success(self):
        with patch.object(server,'ollama',return_value={'message':{'content':''}}):
            self.assertIn(b'502 Bad Gateway',self.request({'messages':[{'role':'user','content':'hi'}]}))


if __name__=='__main__': unittest.main()
