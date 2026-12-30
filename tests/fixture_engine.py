import os,tempfile,sys,threading,json,time,shutil,types,urllib.parse,zipfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
testdir=Path(__file__).resolve().parent
os.chdir(testdir)
tmp=Path(tempfile.mkdtemp(dir=testdir))
zipfile.ZipFile(os.path.join(os.getenv('DISKPEEK_OUT','../dist'),'diskpeek.zip')).extractall(tmp)
base=tmp/'diskpeek'
(tmp/'state').mkdir(mode=0o700,exist_ok=True)
(tmp/'state/update-mode.json').write_text('{"mode":"manual"}')
sys.path.insert(0,str(base))
file=base/'diskpeek_runtime/engine.py'
f=tmp/'sample';f.mkdir()
# Constrain the copied engine to the synthetic tree, including on tmpfs.
file.write_text(file.read_text().replace("dict.fromkeys(ROOTS+[x for x in m if m[x] in LOCAL and x==safe(x)])","[ROOTS[0]]").replace("if any(x!='/' and (x==path","if path!=ROOTS[0] and any(x!='/' and (x==path").replace("DATA='/var/lib/diskpeek'",'DATA='+repr(str(tmp/'state'))).replace("ROOTS=['/',","ROOTS=["+repr(str(f))+","))
assert repr(str(tmp/'state')) in file.read_text() and '[ROOTS[0]]' in file.read_text()
for i in range(165):(f/('sample-%03d'%i)).write_bytes(b'1'*8192)
(f/'needle.txt').write_text('ok')
(f/'logs').mkdir();(f/'logs/a.log').write_bytes(b'1'*2000000)
os.link(f/'needle.txt',f/'link')
(f/'ignore').symlink_to('/etc')
import diskpeek_main
plugin=diskpeek_main.diskpeek_main()
sys.modules['flask']=types.SimpleNamespace(session={'uid':2},request=types.SimpleNamespace(method='POST',headers={'X-DiskPeek':'1','X-DiskPeek-Version':json.loads((base/'info.json').read_text())['versions']}))
assert not plugin.bootstrap(None)['ok']
sys.modules['flask'].session['uid']=1
def api(k,**a):
 r=getattr(plugin,k)(types.SimpleNamespace(**a))
 assert r['ok'],r
 return r['data']
assert not plugin.start_scan(types.SimpleNamespace(root='/etc'))['ok']
