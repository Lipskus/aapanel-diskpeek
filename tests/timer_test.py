exec(open('test.py').read().split('with sync_playwright()')[0])
from diskpeek_runtime import engine as e,services
from unittest.mock import patch
import datetime,io,http.client
r=e.runtime()
assert not api('operations')['options']['enabled']
opts=dict(e.ops.DEFAULTS,root=str(f),schedule=True,quick=True,at='02:00',full=True,day=6,weekly='03:30',exclude=[str(f/'logs')])
e.c.write(e.p('options.json'),opts)
class Clock(datetime.datetime):
 @classmethod
 def now(cls):return cls(2026,12,27,2,0)
with patch.object(e.ops.datetime,'datetime',Clock):
 e.ops.tick(r);e.ops.tick(r)
assert len(e.jobs())==1 and e.jobs()[0]['mode']=='quick'
for _ in range(100):
 time.sleep(.05)
 if e.jobs()[0]['state']=='done':break
assert e.jobs()[0]['count']==167,e.jobs()[0]
class Later(datetime.datetime):
 @classmethod
 def now(cls):return cls(2026,12,27,3,30)
with patch.object(e.ops.datetime,'datetime',Later):e.ops.tick(r)
for _ in range(100):
 time.sleep(.05)
 if e.jobs()[0]['state']=='done':break
assert len(e.jobs())==2 and e.jobs()[0]['mode']=='full' and e.jobs()[0]['state']=='done'
assert str(tmp) not in api('report')['text']
key='sha256:'+'1'*64
out=io.BytesIO(json.dumps([{'Deleted':key}]).encode());out.status=200
with patch.object(http.client.HTTPConnection,'request') as req,patch.object(http.client.HTTPConnection,'getresponse',return_value=out):
 services.remove_image(key)
 assert req.call_args.args==('DELETE','/images/'+key+'?force=false&noprune=true')
print('Timer, exclusions, report, Docker request OK')
srv.shutdown();shutil.rmtree(tmp)
