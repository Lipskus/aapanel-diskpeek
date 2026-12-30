import os,subprocess
out=os.getenv('DISKPEEK_OUT','../dist')
previous=os.getenv('DISKPEEK_PREVIOUS','previous')
assert out!=previous
os.environ['DISKPEEK_OUT']=previous
from fixture_engine import *
j=api('start_scan',root=str(f))
for i in range(100):
 time.sleep(.05)
 if api('job_status')['state']=='done':break
assert api('job_status')['state']=='done'
api('operations',operation='options',options=json.dumps(dict(root=str(f),warn=77)))
with zipfile.ZipFile(os.path.join(out,'diskpeek.zip')) as z:
 assert z.testzip() is None
 assert all(s.startswith('diskpeek/') for s in z.namelist())
 z.extractall(tmp)
 version=json.loads((base/'info.json').read_text())['versions']
for task in ('install','update'):subprocess.run(['bash','install.sh',task],cwd=base,check=True)
# Constrain the copied engine to the synthetic tree, including on tmpfs.
file.write_text(file.read_text().replace("dict.fromkeys(ROOTS+[x for x in m if m[x] in LOCAL and x==safe(x)])","[ROOTS[0]]").replace("if any(x!='/' and (x==path","if path!=ROOTS[0] and any(x!='/' and (x==path").replace("DATA='/var/lib/diskpeek'",'DATA='+repr(str(tmp/'state'))).replace("ROOTS=['/',","ROOTS=["+repr(str(f))+","))
import importlib
import fixture_engine
importlib.reload(diskpeek_main)
sys.modules['flask'].request.headers['X-DiskPeek-Version']=version
plugin=fixture_engine.plugin=diskpeek_main.diskpeek_main()
assert api('bootstrap')['job']['id']==j['id']
assert api('operations')['options']['warn']==77
assert api('operations',operation='baseline',job=j['id'])['baseline']==j['id']
assert version in api('report')['text']
assert api('browse',view='tree')['rows']
print('Previous build to',version,'state OK')
shutil.rmtree(tmp)
