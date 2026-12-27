import os,sys,sqlite3,tempfile,time
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','diskpeek'))
from diskpeek_runtime import engine as e
with tempfile.TemporaryDirectory() as d:
 e.DATA=d
 j=dict(id='test',state='done',root='/')
 with sqlite3.connect(e.p('test.db')) as db:
  db.execute('CREATE TABLE items(id INTEGER PRIMARY KEY,parent INTEGER,name TEXT,dir INTEGER,size INTEGER,logical INTEGER,uid INTEGER,mtime INTEGER,n INTEGER,kind TEXT)')
  db.execute("INSERT INTO items VALUES(1,0,'/',1,1,1,0,1,1,'Other')")
  db.executemany("INSERT INTO items VALUES(?,1,?,1,1,1,0,1,1,'Other')",((i+2,'demo'+str(i)) for i in range(1000)))
  for count in (100000,1000000):
   start=0 if count==100000 else 100000
   db.executemany("INSERT INTO items VALUES(NULL,?,?,0,1,1,0,1,1,'Other')",((2+i%1000,'file'+str(i)) for i in range(start,count)))
   db.commit()
   t=time.monotonic()
   res=e.browse(j,lambda k,default='':{'q':'/demo9/file','view':'files'}.get(k,default))
   assert res['count']==count//1000
   print(count,'path filter seconds',round(time.monotonic()-t,3),'hits',res['count'])

   if count==100000:
    for page in (1,2):
     result=e.browse(j,lambda k,default='':{'q':'/demo9/file','view':'files','page':str(page)}.get(k,default))
     assert result['count']==100 and len(result['rows'])==(50 if page==1 else 0)
     assert not {x['id'] for x in result['rows']}.intersection(x['id'] for x in res['rows'])
