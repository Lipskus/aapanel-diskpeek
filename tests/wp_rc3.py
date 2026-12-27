"""WordPress subtree cost, cancellation and scoped scan startup in a private fixture."""
from fixture_engine import *
from unittest.mock import patch
import sqlite3,importlib.util,fcntl
m=file.with_name('services.py')
m.write_text(m.read_text().replace("PANEL='/www/server/panel/data'","PANEL="+repr(str(tmp))))
site=f/'site'
media=site/'wp-content/uploads/2026'
media.mkdir(parents=True)
(media/'test.jpg').write_bytes(b'x'*8192)
with sqlite3.connect(tmp/'default.db') as db:
 db.execute('create table sites (name text,path text)')
 db.execute('insert into sites values(?,?)',('example.test',str(site)))
def finish(job):
 for _ in range(150):
  state=api('job_status',job=job['id'])
  if state['state']=='done':return state
  time.sleep(.05)
 raise AssertionError(state)
j=finish(api('start_scan',root=str(f)))
key=api('sites',job=j['id'])['rows'][0]['id']
def inspect():return api('sites',job=j['id'],site=key)['groups'][0]['items']
assert inspect()[0]['name']=='test.jpg'
with (tmp/'state/wordpress.lock').open('a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert plugin.sites(types.SimpleNamespace(job=j['id'],site=key))['code']=='busy'
 assert api('bootstrap')['job']['id']==j['id']
with sqlite3.connect(tmp/'state'/(j['id']+'.db')) as db:
 db.row_factory=sqlite3.Row
 root=db.execute("select id from items where name='2026'").fetchone()[0]
 db.executemany("insert into items(id,parent,name,dir,size) values(?,?,?,1,0)",((2000+i,root,str(i)) for i in range(200)))
 db.executemany("insert into items(parent,name,dir,size) values(?,?,0,?)",((2000+i%200 if i<10000 else 1,str(i),i) for i in range(100000)))
 db.commit()
 rows=inspect()
 assert [x['size'] for x in rows]==list(range(9999,9989,-1))
 spec=importlib.util.spec_from_file_location('svc',m)
 svc=importlib.util.module_from_spec(spec);spec.loader.exec_module(svc)
 with patch.object(svc,'time') as clock:
  clock.monotonic.side_effect=[0,1]
  try:svc.site_parts(db,j,key)
  except ValueError as exc:assert 'query limit' in str(exc)
  else:raise AssertionError('No timeout')
 assert db.execute('select sum(size) from items').fetchone()[0]>0
with patch('pwd.getpwuid',side_effect=AssertionError('unexpected NSS lookup')):
 sub=api('start_scan',job=j['id'],subdir=key,mode='full')
assert finish(sub)['root']==str(site)
assert any(x['id']==j['id'] for x in api('bootstrap')['history'])
print('Bounded WP analysis, concurrency, timeout and directory scan OK')
shutil.rmtree(tmp)
