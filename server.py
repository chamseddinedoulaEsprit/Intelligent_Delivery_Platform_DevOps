from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import json
from model_lab import catalog,predict
from examples import example
ROOT=Path(__file__).resolve().parent
class Handler(BaseHTTPRequestHandler):
 def sendj(self,obj,status=200):
  raw=json.dumps(obj,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
 def do_GET(self):
  if self.path=='/api/catalog':return self.sendj(catalog())
  if self.path=='/':
   raw=(ROOT/'index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();return self.wfile.write(raw)
  return self.sendj({'error':'not found'},404)
 def do_POST(self):
  try:
   size=int(self.headers.get('Content-Length','0'))
   if size>2000000:return self.sendj({'error':'Payload too large'},413)
   b=json.loads(self.rfile.read(size) or b'{}')
   if self.path=='/api/example':return self.sendj(example(b['id'],b.get('mode','real')))
   if self.path=='/api/predict':return self.sendj(predict(b['id'],b.get('data',{}),b.get('mode','real'),b.get('version')))
   return self.sendj({'error':'not found'},404)
  except Exception as e:return self.sendj({'error':str(e)},400)
if __name__=='__main__':
 print('Open http://127.0.0.1:8000 — no automatic training')
 ThreadingHTTPServer(('127.0.0.1',8000),Handler).serve_forever()
