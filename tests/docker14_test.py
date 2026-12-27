"""Private loopback HTTP fixture, no Docker daemon and no host operations."""
import os,tempfile,sys,json,socketserver,threading,zipfile,importlib.util
from http.server import BaseHTTPRequestHandler
from pathlib import Path
out=Path(os.getenv('DISKPEEK_OUT','../dist'))
key='sha256:'+'1'*64
seen=[]
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def respond(self,raw):
  body=json.dumps(raw).encode();self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def do_GET(self):
  seen.append(('GET',self.path))
  if len(seen)>2:
   self.respond(dict(Images=[dict(Id=key,Containers=0)]))
   return
  self.respond(dict(Images=[dict(Id=key,RepoTags=[],RepoDigests=[],Size=20000,SharedSize=1200,Containers=0),dict(Id='sha256:'+'2'*64,RepoTags=['live:v1'],Size=400,SharedSize=0,Containers=0)],Containers=[dict(Id='a'*64,Names=['/stopped'],ImageID='sha256:'+'2'*64,State='exited')],Volumes=[dict(Name='data')]))
 def do_DELETE(self):
  seen.append(('DELETE',self.path));self.respond([dict(Deleted=key)])
with tempfile.TemporaryDirectory(dir='/tmp') as td:
 with zipfile.ZipFile(out/'diskpeek.zip') as ar:
  path=ar.extract('diskpeek/diskpeek_runtime/services.py',td)
 spec=importlib.util.spec_from_file_location('services_test',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 m.SOCKET=td+'/docker.sock'
 with socketserver.TCPServer(('127.0.0.1',0),Handler) as srv:
  import socket,types
  m.SOCKET=srv.server_address
  m.socket=types.SimpleNamespace(socket=socket.socket,AF_UNIX=socket.AF_INET,SOCK_STREAM=socket.SOCK_STREAM)
  threading.Thread(target=srv.serve_forever,daemon=True).start()
  try:
   data=m.docker();assert any(x['refs']==1 for x in data['images'])
   assert any(x['refs']==0 and x['unique']==18800 for x in data['images'])
   for invalid in ('','mytag:latest','../volumes/data',key+'/other'):
    try:m.remove_image(invalid);raise AssertionError()
    except ValueError:pass
   m.remove_image(key)
   assert seen==[('GET','/system/df'),('DELETE','/images/'+key+'?force=false&noprune=true')],seen
   assert 'unavailable' in m.docker()
  finally:srv.shutdown()
 print('Only selected image, no force/prune. Stopped container protected.')
