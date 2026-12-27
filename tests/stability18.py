exec(open('wizard_test.py').read().split('setup();j=scan()')[0])
from diskpeek_runtime import engine as e
from unittest.mock import patch
import stat
setup();first=scan();j=scan()
for i in range(14):
 q=api('start_scan',mode='quick',root=str(f))
 if i%2:api('cancel_job',job=q['id'])
 for t in range(100):
  time.sleep(.04)
  if api('job_status')['state'] not in ['queued','running']:break
 b=api('bootstrap')
 assert b['usable']==j and len(b['history'])==3 and (tmp/'state'/(first+'.db')).exists()
 assert op('wiz_files')['rows']
print('14 scan cycles OK')
r=next(x for x in op('wiz_files')['rows'] if x['group']=='temp')
key=json.dumps([r['token']])
x=Path(r['path']);x.write_bytes(b'changed')
result=plugin.operations(types.SimpleNamespace(job=j,operation='wiz_check',keys=key))
assert not result['ok'] and 'no. 1' in result['error'],result
blocked('execute');blocked('wiz_simulate')
op('options',options=json.dumps(dict(enabled=True,root=str(f))),confirm='ENABLE')
assert not any(r['group']=='hold' for r in op('wiz_files')['rows'])
# Import an existing record created by a previous version.
x=f/'home/admin/test.part'
q=Path(e.ops.private(e.runtime()))
key='a'*32
fd=os.open(str(x.parent),e.FLAGS)
parent=e.ops.parentstamp(fd)
os.close(fd)
x.rename(q/key)
st=(q/key).stat()
record=dict(id=key,state='pending',identity=e.ops.stamp(st),path=str(x),size=st.st_size,parent=parent,ts=time.time(),run='legacy')
e.c.write(str(q/(key+'.json')),record)
assert op('status')['quarantine'][0]['inspection']=='Original: missing · Quarantine: matches'
blocked('restore',key=key,confirm='RESTORE')
record['state']='stored'
e.c.write(str(q/(key+'.json')),record)
x.write_text('other');blocked('restore',key=record['id'],confirm='RESTORE');x.unlink()
op('restore',key=record['id'],confirm='RESTORE');assert x.exists()
m=e.ops.module('maintenance')
with patch('grp.getgrgid',return_value=types.SimpleNamespace(gr_name='syslog')):
 for bits in [0o775,0o777]:
  assert m.syslog_dir(types.SimpleNamespace(st_mode=stat.S_IFDIR|bits,st_uid=0,st_gid=3))==(bits==0o775)
opts=op('status')['options'];h=time.localtime().tm_hour
opts.update(quietStart=h,quietEnd=(h+1)%24,minimum=99999)
assert not e.ops.notify(e.runtime(),opts)
opts.update(quietEnd=h)
assert e.ops.notify(e.runtime(),opts)
print('quarantine, conflicts, syslog, quiet hours OK')
srv.shutdown();shutil.rmtree(tmp)
