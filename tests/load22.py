"""Measure checked deletion of synthetic, disposable man cache files only."""
from fixture_wizard import *
for i in range(601):
 add('var/cache/man/cat1/test%d.1.gz'%i,b'\x1f\x8b\x08')
for i in range(301):
 (f/('file%d.zip'%i)).write_bytes(b'zip')
j=scan()
inventory=api('diagnostics',job=j,operation='list')
assert inventory['totals']['backup']['count']==301
assert len(inventory['groups']['backup'])==300
op('options',options=json.dumps(dict(enabled=True,root=str(f))),confirm='ENABLE')
rows=op('wiz_files')['rows']
assert len(rows)==601
for total in (1,100,500):
 batch,rows=rows[:total],rows[total:]
 approval=op('wiz_check',keys=json.dumps([r['token'] for r in batch]),mode='safe')['approval']
 start=time.monotonic()
 op('wiz_run',approval=approval,consent='YES',confirm='EXECUTE')
 for _ in range(1000):
  result=op('status')['task']
  if result['state'] not in ('running','queued'):break
  time.sleep(.04)
 assert result['state']=='done' and result['done']==total,result.get('note')
 assert all(not Path(r['path']).exists() for r in batch)
 print(total,round(time.monotonic()-start,3),flush=True)
srv.shutdown()
shutil.rmtree(tmp)
