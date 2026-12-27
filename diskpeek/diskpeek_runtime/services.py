"""Read-only, optional sources. Do not send raw Docker or panel responses to the client."""
import os, json, sqlite3, socket, http.client, time
from collections import Counter
from contextlib import closing

PANEL='/www/server/panel/data'
SOCKET='/var/run/docker.sock'

def panel_sites():
    for filename in ['db/site.db','db/sites.db','default.db']:
        try:
            uri='file:'+os.path.join(PANEL,filename)+'?mode=ro'
            with closing(sqlite3.connect(uri,uri=True,timeout=.4)) as db:
                db.execute('pragma query_only=ON')
                db.execute('pragma trusted_schema=OFF')
                rows=db.execute('SELECT name,path FROM sites WHERE path IS NOT NULL LIMIT 5000').fetchall()
                if rows:return [(str(n),os.path.normpath(s)) for n,s in rows if isinstance(s,str) and s.startswith('/')]
        except sqlite3.Error:pass
    return []

def locate(db,root,path):
    if not os.path.isabs(path) or os.path.commonpath([root,path])!=root:return None
    rel=os.path.relpath(path,root)
    record=db.execute('select * from items where id=1').fetchone()
    for part in ([] if rel=='.' else rel.split('/')):
        if not record:return None
        record=db.execute('select * from items where parent=? and name=? and dir=1',(record['id'],part)).fetchone()
    return record

def site_parts(db,j,key):
    # Resolve only the requested indexed directory. Do not rebuild all sites.
    parts=[]
    current=key
    while current!=1:
        row=db.execute('SELECT name,parent,dir FROM items WHERE id=?',(current,)).fetchone()
        if not row or not row['dir'] or len(parts)>=96 or not 0<row['parent']<current:
            raise ValueError('Site not found in scan.')
        parts.append(row['name'])
        current=row['parent']
    path=os.path.join(j['root'],*reversed(parts))
    entries=panel_sites()
    if not (any(target==path for _,target in entries) if entries else os.path.dirname(path)=='/www/wwwroot'):
        raise ValueError('Site not found in scan.')
    # The panel may run a cooperative event loop. Bound SQL work even on
    # corrupt indexes. CROSS JOIN keeps the small subtree on the outer loop.
    deadline=time.monotonic()+.4
    db.set_progress_handler(lambda:time.monotonic()>=deadline,2000)
    try:
        return _wordpress(db,j,path)
    except sqlite3.OperationalError as exc:
        if 'interrupt' in str(exc).lower():raise ValueError('WordPress analysis stopped at the query limit. Open the directory in the tree.') from exc
        raise
    finally:
        db.set_progress_handler(None,0)

def _wordpress(db,j,path):
    groups=[]
    for name in ('uploads','plugins','themes','cache'):
        folder=locate(db,j['root'],os.path.join(path,'wp-content',name))
        if not folder:continue
        if name=='uploads':
            sql='''WITH RECURSIVE tree(id) AS (SELECT ? UNION ALL SELECT i.id FROM tree t CROSS JOIN items i INDEXED BY children WHERE i.parent=t.id AND i.dir=1 AND i.id>t.id)
            SELECT i.id,i.name,i.dir,i.size FROM tree t CROSS JOIN items i INDEXED BY children WHERE i.parent=t.id AND i.dir=0 ORDER BY i.size DESC LIMIT 10'''
        else:sql='SELECT id,name,dir,size FROM items WHERE parent=? ORDER BY size DESC LIMIT 10'
        groups.append(dict(name=name,id=folder['id'],size=folder['size'],items=[dict(x) for x in db.execute(sql,(folder['id'],))]))
    return dict(groups=groups)

def sites(db,j):
    root=j['root']
    entries=panel_sites()
    source='aaPanel' if entries else 'Directories /www/wwwroot'
    if not entries:
        base=locate(db,root,'/www/wwwroot')
        if base:
            entries=[(r[0],os.path.join('/www/wwwroot',r[0])) for r in db.execute('select name from items where parent=? and dir=1 limit 5000',(base['id'],))]
        elif os.path.dirname(root)=='/www/wwwroot':entries=[(os.path.basename(root),root)]
    records={}
    missing=0
    for name,path in entries:
        if path in records:
            records[path]['aliases'].append(name);continue
        row=locate(db,root,path)
        if not row:missing+=1;continue
        children=[dict(name=x['name'],size=x['size'],id=x['id']) for x in db.execute('select * from items where parent=? and dir=1 order by size desc limit 6',(row['id'],))]
        wp=locate(db,root,os.path.join(path,'wp-content'))
        media=locate(db,root,os.path.join(path,'wp-content/uploads'))
        cache=locate(db,root,os.path.join(path,'wp-content/cache')) or locate(db,root,os.path.join(path,'cache'))
        records[path]=dict(id=row['id'],name=name,path=path,size=row['size'],files=row['n'],aliases=[],children=children,
            cms='WordPress' if wp else '—',media=media['size'] if media else None,cache=cache['size'] if cache else None)
    for path,r in records.items():
        parent=os.path.dirname(path)
        while parent not in records and parent!=os.path.dirname(parent):parent=os.path.dirname(parent)
        r['nested']=parent in records and parent!=path
    return dict(rows=sorted(records.values(),key=lambda x:-x['size']),missing=missing,source=source,
        total=sum(r['size'] for r in records.values() if not r['nested']))

def docker():
    class Local(http.client.HTTPConnection):
        def connect(self):
            self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
            self.sock.settimeout(9)
            self.sock.connect(SOCKET)
    try:
        with closing(Local('localhost')) as conn:
            conn.request('GET','/system/df',headers={'Connection':'close'})
            res=conn.getresponse()
            if res.status!=200:raise ValueError()
            raw=res.read(16*1024*1024+1)
            if len(raw)>16*1024*1024:raise ValueError()
            data=json.loads(raw)
            # Missing reference information is never equivalent to zero users.
            if not isinstance(data,dict) or any(k not in data or (data[k] is not None and not isinstance(data[k],list)) for k in ('Images','Containers')):
                return dict(unavailable='Incomplete Docker data. Refresh to try again.')
        images=[];containers=[];volumes=[];cache=[]
        def size(n):return n if type(n) is int and n>=0 else None
        refs=Counter()
        for x in data.get('Containers') or []:
            if not x.get('ImageID'):return dict(unavailable='Incomplete Docker data. Refresh to try again.')
            refs[x['ImageID']]+=1
            containers.append(dict(imageKey=x.get('ImageID'),name=(x.get('Names') or [x['Id']])[0].lstrip('/'),id=x['Id'][:12],info=x.get('Image'),size=size(x.get('SizeRw')),status=x.get('State') or '—',project=(x.get('Labels') or {}).get('com.docker.compose.project','—')))
        seen=set()
        for x in data.get('Images') or []:
            key=x['Id']
            if key in seen:return dict(unavailable='Incomplete Docker data. Refresh to try again.')
            seen.add(key)
            total=size(x.get('Size'));shared=size(x.get('SharedSize'))
            count=size(x.get('Containers'))
            used=max(refs[key],count or 0)
            labels=x.get('Labels') if isinstance(x.get('Labels'),dict) else {}
            allowed=('org.opencontainers.image.title','org.opencontainers.image.source','org.label-schema.name','org.label-schema.vcs-url','com.docker.compose.project','com.docker.compose.service')
            images.append(dict(fullId=key,labels={k:labels[k] for k in allowed if k in labels},digest=sorted(x.get('RepoDigests') or []),name=', '.join(x.get('RepoTags') or []) or 'Untagged',id=key.split(':')[-1][:12],size=total,
                shared=shared,created=size(x.get('Created')),unique=total-shared if total!=None and shared!=None and shared<=total else None,refs=used if count!=None or used else None,
                status='In use' if used else ('Unreferenced' if count==0 else 'Unknown')))
        for x in data.get('Volumes') or []:
            u=x.get('UsageData') or {}
            volumes.append(dict(name=x['Name'],info=x.get('Driver'),size=size(u.get('Size')),refs=size(u.get('RefCount')),status='Protected'))
        for x in data.get('BuildCache') or []:
            cache.append(dict(name=x.get('Type') or 'BuildKit',id=(x.get('ID') or '')[:12],size=size(x.get('Size')),status='In use' if x.get('InUse') else 'Cache'))
        for items in (images,containers,volumes,cache):items.sort(key=lambda i:-(i['size'] or 0))
        projects={}
        for item in containers:
            name=item['project'] or '—'
            members=projects.setdefault(name,[])
            members.append(item)
        summary=[dict(name=k if k!='—' else 'Unassigned',id=str(len(v)),info=', '.join(x['name'] for x in v),size=sum(x['size'] for x in v) if all(x['size'] is not None for x in v) else None,status=str(sum(x['status']=='running' for x in v))+' running') for k,v in projects.items()]
        return dict(projects=summary,images=images,containers=containers,volumes=volumes,cache=cache,layers=size(data.get('LayersSize')),ts=time.time())
    except FileNotFoundError:msg='No local Docker socket detected.'
    except PermissionError:msg='Docker read access denied.'
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError,http.client.HTTPException):msg='Docker timed out or does not support this stats format.'
    return dict(unavailable=msg)

def compare(old,new,db1,db2,path,offset):
    if not (old['state']==new['state']=='done' and old['root']==new['root'] and old.get('exclusions',[])==new.get('exclusions',[]) and old['disk'].get('device') and old['disk']['device']==new['disk'].get('device')):
        raise ValueError('Two full scans of the same directory and disk required.')
    root=new['root']
    path=os.path.normpath(path or root)
    if not path.startswith('/') or os.path.commonpath([path,root])!=root:raise ValueError('Invalid scope.')
    a,b=locate(db1,root,path),locate(db2,root,path)
    if not (a or b):raise ValueError('Missing directory')
    import heapq
    def pairs(db,r):
        if r:
            yield from db.execute('select name,size,dir from items where parent=? order by name',(r['id'],))
    count=0
    def changes():
        nonlocal count
        left,right=iter(pairs(db1,a)),iter(pairs(db2,b))
        x,y=next(left,None),next(right,None)
        while x or y:
            before=after=None
            if x and (not y or x[0]<y[0]):before,x=x,next(left,None)
            elif y and (not x or y[0]<x[0]):after,y=y,next(right,None)
            else:before,after=x,y;x,y=next(left,None),next(right,None)
            v1=before[1] if before else 0;v2=after[1] if after else 0
            isdir=bool((before and before[2]) or (after and after[2]))
            if not isdir and before and after and v1==v2:continue
            count+=1
            yield dict(name=(after or before)[0],old=v1,new=v2,delta=v2-v1,dir=isdir,
                        status='New' if not before else 'Gone' if not after else 'Type changed' if before[2]!=after[2] else 'Change' if v1!=v2 else 'Unchanged')
    rows=heapq.nlargest(offset+50,changes(),key=lambda r:abs(r['delta']))[offset:]
    # Bound recursive comparisons to small branches. Never open scanned files.
    top=None
    if sum(r['n'] for r in (a,b) if r)<=20000 and offset==0:
        deadline=time.monotonic()+1.5
        def amounts(db,r):
            if not r:return {}
            sql='''WITH RECURSIVE tree(id,prefix) AS (
                SELECT ?,'' UNION ALL SELECT i.id,t.prefix||i.name||'/' FROM items i JOIN tree t ON t.id=i.parent WHERE i.dir=1)
                SELECT t.prefix||i.name,i.size FROM items i JOIN tree t ON t.id=i.parent WHERE i.dir=0 LIMIT 20001'''
            db.set_progress_handler(lambda:int(time.monotonic()>deadline),2500)
            try:
                totals={};length=0
                for name,n in db.execute(sql,(r['id'],)):
                    length+=len(name)
                    if length>2000000 or name in totals or len(totals)>=20000:raise OverflowError()
                    totals[name]=n
                return totals
            finally:db.set_progress_handler(None,0)
        try:
            l,r=amounts(db1,a),amounts(db2,b)
            keys=heapq.nsmallest(10,(k for k in l.keys()|r.keys() if l.get(k)!=r.get(k)),key=lambda k:(-abs(r.get(k,0)-l.get(k,0)),k))
            top=[dict(path=os.path.join(path,k),old=l.get(k),new=r.get(k),delta=r.get(k,0)-l.get(k,0)) for k in keys]
        except (sqlite3.OperationalError,OverflowError):pass
    return dict(top=top,path=path,root=root,up=os.path.dirname(path) if path!=root else None,rows=rows,count=count,
        old=a['size'] if a else 0,new=b['size'] if b else 0,start=old['created'],end=new['created'])

def remove_image(key):
    import re
    if not re.fullmatch('sha256:[a-f0-9]{64}',key):raise ValueError('Invalid image ID.')
    class Local(http.client.HTTPConnection):
        def connect(self):
            self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
            self.sock.settimeout(20);self.sock.connect(SOCKET)
    with closing(Local('localhost')) as conn:
        conn.request('DELETE','/images/'+key+'?force=false&noprune=true',headers={'Connection':'close'})
        r=conn.getresponse()
        if r.status!=200:raise ValueError('Docker refused deletion. Check references and tags.')
        if not any(x.get('Deleted')==key for x in json.loads(r.read(1024*1024))):
            raise ValueError('Check Docker. ID deletion unconfirmed.')

def same_disk(device):
    class Local(http.client.HTTPConnection):
        def connect(self):
            self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
            self.sock.settimeout(4)
            self.sock.connect(SOCKET)
    try:
        with closing(Local('localhost')) as conn:
            conn.request('GET','/info',headers={'Connection':'close'})
            res=conn.getresponse()
            if res.status!=200:return False
            root=json.loads(res.read(2*1024*1024))['DockerRootDir']
            return os.path.isabs(root) and str(os.stat(root).st_dev)==str(device)
    except (OSError,ValueError,TypeError,KeyError,http.client.HTTPException):return False
