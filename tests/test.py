import os
import os,tempfile,sys,threading,json,time,shutil,types,urllib.parse,zipfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
tmp=Path(tempfile.mkdtemp(dir=os.getcwd()))
zipfile.ZipFile(os.path.join(os.getenv('DISKPEEK_OUT','../dist'),'diskpeek.zip')).extractall(tmp)
base=tmp/'diskpeek'
(tmp/'state').mkdir(mode=0o700,exist_ok=True)
(tmp/'state/update-mode.json').write_text('{"mode":"manual"}')
sys.path.insert(0,str(base))
file=base/'diskpeek_runtime/engine.py'
f=tmp/'sample';f.mkdir()
# Constrain the copied engine to the synthetic tree, including on tmpfs.
file.write_text(file.read_text().replace("dict.fromkeys(ROOTS+[x for x in m if m[x] in LOCAL and x==safe(x)])","[ROOTS[0]]").replace("if any(x!='/' and (x==path","if path!=ROOTS[0] and any(x!='/' and (x==path").replace("DATA='/var/lib/diskpeek'",'DATA='+repr(str(tmp/'state'))).replace("ROOTS=['/',","ROOTS=["+repr(str(f))+","))
for i in range(165):(f/('sample-%03d'%i)).write_bytes(b'1'*8192)
(f/'needle.txt').write_text('ok')
(f/'logs').mkdir();(f/'logs/a.log').write_bytes(b'1'*2000000)
os.link(f/'needle.txt',f/'link')
(f/'ignore').symlink_to('/etc')
import diskpeek_main
plugin=diskpeek_main.diskpeek_main()
sys.modules['flask']=types.SimpleNamespace(session={'uid':2},request=types.SimpleNamespace(method='POST',headers={'X-DiskPeek':'1'}))
assert not plugin.bootstrap(None)['ok']
sys.modules['flask'].session['uid']=1
def api(k,**a):
 r=getattr(plugin,k)(types.SimpleNamespace(**a))
 assert r['ok'],r
 return r['data']
assert not plugin.start_scan(types.SimpleNamespace(root='/etc'))['ok']
class H(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  self.send_response(200);self.send_header('Content-type','text/html;charset=utf-8');self.end_headers();self.wfile.write(b'<!DOCTYPE html><body style="background:#edf1f5">'+(base/'index.html').read_bytes()+b'</body>')
 def do_POST(self):
  k=urllib.parse.parse_qs(self.path.split('?')[1])['s'][0]
  a=dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers['content-length'])).decode()))
  if k not in ('bootstrap','browse','details','sites','compare','diagnostics','docker_stats','operations','report','updates','start_scan','cancel_job','job_status') or self.headers.get('X-DiskPeek')!='1':
   self.send_error(403);return
  r=getattr(plugin,k)(types.SimpleNamespace(**a))
  self.send_response(200);self.send_header('Content-type','application/json');self.end_headers();self.wfile.write(json.dumps(r).encode())
srv=ThreadingHTTPServer(('127.0.0.1',0),H)
threading.Thread(target=srv.serve_forever,daemon=True).start()
# with sync_playwright()
