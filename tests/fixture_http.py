from fixture_engine import *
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
