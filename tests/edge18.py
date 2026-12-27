exec(open('wizard_test.py').read().split('setup();j=scan()')[0])
from diskpeek_runtime import engine as e
from unittest.mock import patch
import concurrent.futures,stat
setup();j=scan()
svc=file.with_name('services.py')
svc.write_text(svc.read_text()+"""
original=docker
def docker():
 import time
 open("""+repr(str(tmp/'docker'))+""",'w').close()
 time.sleep(1.6)
 return original()
def same_disk(device):return False
""")
with concurrent.futures.ThreadPoolExecutor(2) as pool:
 result=pool.submit(op,'wiz_images')
 for _ in range(100):
  if (tmp/'docker').exists():break
  time.sleep(.025)
 assert (tmp/'docker').exists()
 start=time.monotonic();op('status');elapsed=time.monotonic()-start
 assert elapsed<.3,elapsed
 row=result.result()['rows'][0];assert row['otherDisk'] and row['estimate']==0 and row['unique']>0
 print('Docker status',elapsed)
d=api('diagnostics',operation='list',job=j)
r=next(r for r in d['groups']['backup'] if r['name']=='test.part')
d=api('diagnostics',operation='defer',key=r['key'],job=j,version=d['version'])
assert d['later']
op('options',options=json.dumps(dict(enabled=True,root=str(f))),confirm='ENABLE')
assert not any(r['group']=='hold' for r in op('wiz_files')['rows'])
api('diagnostics',operation='restore_tip',key=r['path'],job=j,version=d['version'])
assert not any(r['group']=='hold' for r in op('wiz_files')['rows'])
r=next(r for r in op('wiz_files')['rows'] if r['group']=='apt')
a=op('wiz_check',keys=json.dumps([r['token']]))
doc=e.c.read(str(tmp/'state/wizard.json'));doc['until']=time.time()-1;e.c.write(str(tmp/'state/wizard.json'),doc)
blocked('wiz_run',approval=a['approval'],consent='YES',confirm='EXECUTE')
assert Path(r['path']).exists()
print('defer, settings, expired approval OK')
srv.shutdown();shutil.rmtree(tmp)
