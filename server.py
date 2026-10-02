from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import json
from model_lab import catalog,predict,train_all,MODEL_DIR,evaluate_all
ROOT=Path(__file__).resolve().parent

class Handler(BaseHTTPRequestHandler):
 def sendj(self,obj,status=200):
  raw=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
 def do_GET(self):
  if self.path=='/api/health': return self.sendj({'ok':True,'local_models':len(list(MODEL_DIR.glob('*.joblib'))),'total_ideas':len(catalog())})
  if self.path=='/api/catalog': return self.sendj(catalog())
  if self.path=='/':
   raw=(ROOT/'index.html').read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); return self.wfile.write(raw)
  return self.sendj({'error':'not found'},404)
 def do_POST(self):
  try:
   size=int(self.headers.get('Content-Length','0')); body=json.loads(self.rfile.read(size) or b'{}')
   if self.path=='/api/predict': return self.sendj(predict(body['id'],body.get('scenario',{})))
   if self.path=='/api/predict-all': return self.sendj({'results':evaluate_all(body.get('scenario',{}))})
   if self.path=='/api/train': return self.sendj({'trained':train_all()})
   return self.sendj({'error':'not found'},404)
  except Exception as e: return self.sendj({'error':str(e)},400)
 def log_message(self,fmt,*args): print(fmt%args)

if __name__=='__main__':
 if not list(MODEL_DIR.glob('*.joblib')):
  print('Aucun modèle local trouvé. Entraînement de baselines sur des données de démonstration…')
  train_all()
 print('Modèles prêts. Ouvrez http://127.0.0.1:8000')
 ThreadingHTTPServer(('127.0.0.1',8000),Handler).serve_forever()
