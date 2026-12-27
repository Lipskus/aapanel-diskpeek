import os, sys, re, time, stat, sqlite3, subprocess, uuid, shutil, pwd, platform, importlib.util
from collections import Counter

HERE=os.path.dirname(os.path.realpath(__file__))
spec=importlib.util.spec_from_file_location('diskpeek_common',os.path.join(HERE,'common.py'))
c=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
c.WORKER=__name__=="__main__"
import types
def runtime():return types.SimpleNamespace(**globals())
ops_spec=importlib.util.spec_from_file_location('dp_operations',os.path.join(HERE,'operations.py'))
ops=importlib.util.module_from_spec(ops_spec)
ops_spec.loader.exec_module(ops)
wizard=ops.module('wizard')
areas=ops.module('areas')
health=ops.module('health')
reports=ops.module('reports')
DATA='/var/lib/diskpeek'
M=1024**2
FLAGS=os.O_DIRECTORY|os.O_NOFOLLOW|os.O_RDONLY
ROOTS=['/','/www','/www/wwwroot','/www/backup','/www/wwwlogs','/var/log','/var/cache','/var/lib/docker','/var/lib/containerd','/home']
LOCAL={'ext2','ext3','ext4','btrfs','xfs','zfs','f2fs','vfat','exfat','bcachefs'}
ACTIVE=('queued','running','stopping')
def p(name): return os.path.join(DATA,name)
def safe(s): return os.fsencode(s).decode('utf8','backslashreplace')
def mounts():
    result={}
    with open('/proc/self/mountinfo','rb') as f:
        for line in f:
            a,b=line.split(b' - ',1)
            path=re.sub(rb'\\([0-7]{3})',lambda m:bytes([int(m[1],8)]),a.split()[4])
            result[os.fsdecode(path)]=b.split()[0].decode('ascii','replace')
    return result

def open_dir(path):
    fd=os.open('/',FLAGS)
    try:
        for part in path.split('/'):
            if not part: continue
            if part in ('.','..'): raise ValueError('Invalid directory')
            child=os.open(part,FLAGS,dir_fd=fd)
            os.close(fd)
            fd=child
        return fd
    except BaseException:
        os.close(fd)
        raise

def capacity(fd):
    v=os.fstatvfs(fd)
    return dict(device=str(os.fstat(fd).st_dev),total=v.f_blocks*v.f_frsize,free=v.f_bavail*v.f_frsize,
        used=(v.f_blocks-v.f_bfree)*v.f_frsize,reserve=(v.f_bfree-v.f_bavail)*v.f_frsize,
        inode=round(100*(v.f_files-v.f_ffree)/v.f_files,2) if v.f_files else None)

def roots():
    m=mounts()
    out=[]
    for path in dict.fromkeys(ROOTS+[x for x in m if m[x] in LOCAL and x==safe(x)]):
        if path==DATA or path.startswith(DATA+'/') or any(path.startswith(x+'/') for x in ('/proc','/sys','/dev','/run','/var/lib/docker','/var/lib/containerd')):continue
        if any(x!='/' and (x==path or path.startswith(x+'/')) and m[x] not in LOCAL for x in m):continue
        try:
            fd=open_dir(path)
            try: out.append(dict(path=path,fs=m.get(max((x for x in m if path==x or path.startswith(x.rstrip('/')+'/')),key=len,default='/'),'—'),**capacity(fd)))
            finally: os.close(fd)
        except OSError: pass
    return out

def category(path):
    x=path.lower()
    if x.startswith(('/var/lib/docker/','/var/lib/containerd/','/www/server/docker/')): return 'Containers'
    if '/backup/' in x or '/backups/' in x:return 'Backups'
    if '/log/' in x or '/wwwlogs/' in x or x.endswith('.log'):return 'Logs'
    if x.startswith('/www/wwwroot/'):return 'Websites'
    if x.startswith(('/var/lib/mysql/','/www/server/data/','/var/lib/postgresql/')):return 'Databases'
    if x.startswith('/www/server/panel/'):return 'aaPanel'
    if x.startswith(('/usr/','/etc/','/boot/','/lib/')):return 'System'
    return 'Other'

class Stop(Exception): pass

def scan(j):
    job=j['id']
    idx=p(job+'.db')
    j.update(state='running',current=j['root'],count=0,dirs=0,bytes=0,errors=0,skipped=0,duplicates=0,examples=[],categories={})
    meta=p(job+'.json')
    c.write(meta,j)
    m=mounts()
    start=time.monotonic()
    last=start
    survey=areas.Survey();patterns={};custom=health.discovery() if j['root']=='/' else {}
    total=Counter()
    counts=Counter()
    root=j['root']
    quick=j['mode']=='quick'
    options=ops.cfg(runtime())
    previous=sum(os.stat(p(x)).st_size for x in os.listdir(DATA) if x.endswith('.db'))
    limit=min(options['budget']*M-previous,shutil.disk_usage(DATA).free-32*M)
    if emergency():limit=min(limit,8*M)
    if limit<M: raise ValueError('Not enough index space. Keep 32 MiB free and check index budget.')
    with c.database(idx,True) as db:
        db.execute('pragma max_page_count='+str(limit//4096))
        db.executescript('''CREATE TABLE items(id INTEGER PRIMARY KEY,parent INTEGER,name TEXT,dir INTEGER,size INTEGER,logical INTEGER,uid INTEGER,mtime INTEGER,n INTEGER,kind TEXT);
        CREATE INDEX lookup ON items(parent,name);
        CREATE INDEX children ON items(parent,dir,size);
        CREATE INDEX sizes ON items(dir,size);
        CREATE TABLE fileareas(area TEXT,id INTEGER PRIMARY KEY,part TEXT);
        CREATE INDEX area_lookup ON fileareas(area);
        CREATE TABLE verified(id INTEGER PRIMARY KEY,identity TEXT);
        CREATE TABLE seen(k TEXT PRIMARY KEY) WITHOUT ROWID;''')
        def note(path,reason,err=True):
            j['errors' if err else 'skipped']+=1
            if len(j['examples'])<12 and (err or len(j['examples'])<4):
                j['examples'].append([safe(path)[:300],reason])
        def check(path,force=False):
            nonlocal last
            now=time.monotonic()
            if now-last<.35 and not force:return
            db.commit()
            last=now
            j.update(current=safe(path),categories=dict(total),counts=dict(counts),elapsed=int(now-start))
            c.write(meta,j)
            if os.path.exists(p(job+'.stop')):raise Stop('Cancelled')
            if shutil.disk_usage(DATA).free<32*M:raise Stop('Insufficient free space')
            if quick and now-start>15:raise Stop('Quick scan limit')
        def walk(fd,path,parent,depth):
            st=os.fstat(fd)
            row=db.execute('insert into items values(NULL,?,?,1,0,0,?,?,0,?)',(parent,safe(os.path.basename(path) or '/'),st.st_uid,int(st.st_mtime),category(path+'/'))).lastrowid
            j['dirs']+=1
            size=logical=n=0
            try:
                with os.scandir(fd) as entries:
                    for e in entries:
                        check(path)
                        child=os.path.join(path,e.name)
                        try:
                            if child in j.get('exclusions',options['exclude']) or child in m or child==DATA or child in ('/proc','/sys','/dev','/run'):
                                note(child,'Mount or exclusion',False);continue
                            s=e.stat(follow_symlinks=False)
                            if s.st_dev!=st.st_dev or stat.S_ISLNK(s.st_mode):
                                note(child,'Link or other disk',False);continue
                            if stat.S_ISDIR(s.st_mode):
                                if depth>=90:note(child,'Depth limit');continue
                                if quick and depth>=3:note(child,'Quick scope',False);continue
                                sub=os.open(e.name,FLAGS,dir_fd=fd)
                                try:
                                    t=os.fstat(sub)
                                    if (t.st_dev,t.st_ino)!=(s.st_dev,s.st_ino):note(child,'Directory changed');continue
                                    b,l,k=walk(sub,child,row,depth+1)
                                    size+=b; logical+=l; n+=k
                                finally:os.close(sub)
                            elif stat.S_ISREG(s.st_mode):
                                b=s.st_blocks*512
                                if s.st_nlink>1 and not db.execute('insert or ignore into seen values(?)',(str(s.st_ino),)).rowcount:
                                    b=0;j['duplicates']+=1
                                match=areas.locate(child)
                                if custom and not match and child.startswith(tuple(custom)):
                                    match=next(v for prefix,v in custom.items() if child.startswith(prefix))
                                kind=category(child)
                                if match and kind=='Other':kind=areas.CATEGORIES[match[0]]
                                if match and match[0] in ('trash','crash','journal'):kind=areas.CATEGORIES[match[0]]
                                if match and match[0]=='db':
                                    kind={'Installation and libraries':'Database software','Database logs':'Database logs','WAL and binlogs':'WAL and binlogs'}.get(match[1],'Databases')
                                if match and match[1]=='Sources and builds':kind='Sources and builds'
                                fid=db.execute('insert into items values(NULL,?,?,0,?,?,?,?,1,?)',(row,safe(e.name),b,s.st_size,s.st_uid,int(s.st_mtime),kind)).lastrowid
                                if match:
                                    survey.add(match,fid,b,s)
                                    db.execute('insert into fileareas values(?,?,?)',(match[0],fid,match[1]))
                                rule=wizard.kind(child)
                                if rule:
                                    tally=patterns.setdefault(rule,[0,0]);tally[0]+=1;tally[1]+=b
                                    db.execute('insert into verified values(?,?)',(fid,ops.json.dumps([ops.stamp(s),ops.parentstamp(fd)])))
                                total[kind]+=b;counts[kind]+=1
                                size+=b;logical+=s.st_size;n+=1
                                j['count']+=1;j['bytes']+=b
                        except OSError:note(child,'Read error')
            except OSError:note(path,'Access denied')
            db.execute('update items set size=?,logical=?,n=? where id=?',(size,logical,n,row))
            return size,logical,n
        fd=open_dir(root)
        try:
            j['disk']=capacity(fd)
            try:
                walk(fd,root,0,0)
                check(root,True)
                j['state']='partial' if j['errors'] or quick else 'done'
            except Stop as exc:
                db.commit()
                j.update(state='cancelled' if str(exc)=='Cancelled' else 'partial',reason=str(exc))
            except sqlite3.OperationalError as exc:
                if 'full' not in str(exc):raise
                db.rollback()
                j.update(state='partial',reason='Index limit • narrow scan scope')
            if j['state']!='done':
                # Rebuild incomplete directory totals from committed children only.
                db.execute('pragma max_page_count=2147483646')
                for r in db.execute('select id from items where dir=1 order by id desc'):
                    db.execute('update items set (size,logical,n)=(select coalesce(sum(size),0),coalesce(sum(logical),0),coalesce(sum(n),0) from items where parent=?) where id=?',(r[0],r[0]))
                db.commit()
                breakdown=db.execute('select kind,count(*),sum(size) from items where dir=0 group by kind').fetchall()
                j['counts']={k:n for k,n,b in breakdown}
                j['categories']={k:b for k,n,b in breakdown}
                j['count']=sum(j['counts'].values())
                j['bytes']=sum(j['categories'].values())
        finally:os.close(fd)
    if j['state']=='done':j['survey']=dict(survey.finish(),revision=14,areaIndex=True,partIndex=True,patterns=patterns,customCount=len(custom))
    j.update(elapsed=int(time.monotonic()-start),finished=int(time.time()),current='')
    c.write(meta,j)
    # Keep compact occupancy readings after the two file indexes rotate.
    if j['state'] in ('done','partial'):
        try:
            readings=c.read(p('measurements.json')) or []
            readings=[r for r in readings if r['ts']>=time.time()-options['days']*86400]
            readings.append(dict(ts=j['created'],device=j['disk']['device'],used=j['disk']['used'],total=j['disk']['total'],root=j['root']))
            c.write(p('measurements.json'),readings[-1024:])
        except OSError:pass

def jobs():
    result=[]
    for f in os.listdir(DATA):
        if not re.fullmatch('[a-f0-9]{32}\\.json',f):continue
        try:j=c.read(p(f))
        except (ValueError,OSError):continue
        if isinstance(j,dict) and j.get('id')==f[:-5] and isinstance(j.get('created'),(int,float)) and isinstance(j.get('root'),str) and 'state' in j:result.append(j)
    return sorted(result,key=lambda j:j['created'],reverse=True)

def fullpath(db,j,row):
    parts=[]
    while row['parent']:
        if len(parts)>95:raise ValueError('Inconsistent index. Run diagnostics.')
        parts.append(row['name'])
        row=db.execute('select * from items where id=?',(row['parent'],)).fetchone()
    return os.path.join(j['root'],*reversed(parts))

def browse(j,a,detail=False):
    with c.database(p(j['id']+'.db')) as db:
        from functools import lru_cache
        @lru_cache(maxsize=256)
        def parent_path(parent):
            ancestor=db.execute('select * from items where id=?',(parent,)).fetchone()
            if ancestor is None:raise ValueError('Missing parent in scan index.')
            return fullpath(db,j,ancestor)
        @lru_cache(maxsize=256)
        def username(uid):
            try:return pwd.getpwuid(uid).pw_name
            except (KeyError,OverflowError):return str(uid)
        def entry(r):
            d=dict(r)
            d['path']=os.path.join(parent_path(r['parent']),r['name']) if r['parent'] else j['root']
            d['owner']=username(d['uid'])
            return d
        rid=int(a('item','1'))
        row=db.execute('select * from items where id=?',(rid,)).fetchone()
        if not row:return dict(rows=[],count=0,parent=None)
        if detail:
            children=[entry(r) for r in db.execute('select * from items where parent=? order by size desc limit 6',(rid,))] if row['dir'] else []
            position=db.execute('select count(*) from items where parent=? and (size>? or (size=? and id<?))',(row['parent'],row['size'],row['size'],rid)).fetchone()[0]
            return dict(item=entry(row),children=children,folderPage=position//50)
        tree=a('view')=='tree'
        query=a('q')[:180].casefold()
        where=['parent=?'] if tree else ['dir=0']
        params=[rid] if tree else []
        if query:
            if '/' in query:
                from functools import lru_cache
                @lru_cache(maxsize=65536)
                def prefix(parent):
                    if not parent:return ''
                    row=db.execute('select name,parent from items where id=?',(parent,)).fetchone()
                    if not row:raise ValueError('Incomplete path index.')
                    if not row['parent']:return j['root'].rstrip('/').casefold()+'/'
                    return prefix(row['parent'])+row['name'].casefold()+'/'
                db.create_function('matchpath',2,lambda parent,name:int(query in prefix(parent)+name.casefold()))
                where.append('matchpath(parent,name)=1')
            else:
                db.create_function('matches',1,lambda s:int(query in s.casefold()))
                where.append('matches(name)=1')
        if a('ext'):
            db.create_function('extmatch',1,lambda s:int(s.casefold().endswith('.'+a('ext').strip('.').casefold())))
            where.append('extmatch(name)=1')
        if a('since'):
            where.append('mtime>=?');params.append(int(a('since')))
        if a('area') and not tree:
            if not (j.get('survey') or {}).get('areaIndex') or a('area') not in areas.TITLES:raise ValueError('Rescan to see full area list.')
            where.append('id in (select id from fileareas where area=?)');params.append(a('area'))
            if a('part'):
                if not j['survey'].get('partIndex'):raise ValueError('Rescan to filter by subtype.')
                where.append('id in (select id from fileareas where area=? and part=?)')
                params.extend([a('area'),a('part')])
            if a('outside')=='1':where.append('id not in (select id from verified)')
        if a('kind'):where.append('kind=?');params.append(a('kind'))
        if a('minimum'):where.append('size>=?');params.append(int(a('minimum'))*M)
        if a('owner'):
            try:uid=int(a('owner')) if a('owner').isdigit() else pwd.getpwnam(a('owner')).pw_uid
            except KeyError:uid=-1
            where.append('uid=?');params.append(uid)
        sql=' from items where '+' and '.join(where)
        sort=a('sort')
        if sort not in ('name','mtime','size','n','logical'):sort='size'
        order=' order by '+sort+(' asc' if a('asc')=='1' else ' desc')+',id limit 50 offset ?'
        offset=max(0,int(a('page','0')))*50
        if '/' in query and len(query)>=4 and not tree and sqlite3.sqlite_version_info>=(3,25,0):
            # One evaluation of matchpath per record. Keep the window narrow,
            # then fetch just the visible rows by primary key in display order.
            extra='' if sort=='size' else ','+sort
            fields='id,size'+extra+',count(*) over () as hits'
            if a('area'):fields+=',sum(size) over () as bytes_found'
            ids=db.execute('select '+fields+sql+order,params+[offset]).fetchall()
            count=ids[0]['hits'] if ids else 0
            total=(ids[0]['bytes_found'] if ids else 0) if a('area') else None
            if not ids and offset:
                count,amount=db.execute('select count(*),coalesce(sum(size),0)'+sql,params).fetchone()
                if a('area'):total=amount
            rows=[entry(db.execute('select * from items where id=?',(i['id'],)).fetchone()) for i in ids]
        else:
            count,total=db.execute('select count(*),coalesce(sum(size),0)'+sql,params).fetchone() if a('area') else (db.execute('select count(*)'+sql,params).fetchone()[0],None)
            rows=[entry(r) for r in db.execute('select *'+sql+order,params+[offset])]
        if tree and j['state']=='done' and j.get('disk',{}).get('device'):
            prev=None if emergency() else previous(j,jobs())
            if prev:
                try:
                    with c.database(p(prev['id']+'.db')) as old:
                        par=1
                        rel=os.path.relpath(fullpath(db,j,row),j['root'])
                        for part in ([] if rel=='.' else rel.split('/')):
                            found=old.execute('select id from items where parent=? and name=? and dir=1',(par,part)).fetchone()
                            if not found:par=None;break
                            par=found[0]
                        if par:
                            for rec in rows:
                                orig=old.execute('select size from items where parent=? and name=? and dir=?',(par,rec['name'],rec['dir'])).fetchone()
                                if orig: rec['delta']=rec['size']-orig[0]
                except (OSError,ValueError,sqlite3.Error):pass
        return dict(rows=rows,count=count,total=total,parent=entry(row))

def baseline():
    return (c.read(p('baseline.json')) or {}).get('id','')

def emergency():
    return shutil.disk_usage(DATA).free<128*M

def usable(history):
    return next((x for x in history if x['state']=='done' and x['mode']=='full' and (x.get('survey') or {}).get('revision')==14 and os.path.isfile(p(x['id']+'.db'))),None)

def compatible(j,other):
    return (j['state']==other['state']=='done' and j['root']==other['root'] and
            j['disk']['device']==other['disk']['device'] and j.get('exclusions',[])==other.get('exclusions',[]))

def previous(j,history):
    candidates=[x for x in history if x['created']<j['created'] and compatible(j,x)]
    return next((x for x in candidates if x['id']==baseline()),candidates[0] if candidates else None)

def os_label():
    try:
        with open('/etc/os-release') as f:
            for line in f:
                if line.startswith('PRETTY_NAME='): return line.split('=',1)[1].strip().strip('"')
    except OSError: pass
    return platform.system()

def forecast(history,mode):
    good=usable(history)
    keep={baseline()}
    if good:
        keep.add(good['id'])
        prior=previous(good,history) if mode=='quick' else None
        if prior:keep.add(prior['id'])
    elif history:keep.add(history[0]['id'])
    files={x[:-3]:os.stat(p(x)).st_size for x in os.listdir(DATA) if x.endswith('.db')}
    drop={j['id'] for j in history}-keep
    used=sum(v for k,v in files.items() if k not in drop)
    free=shutil.disk_usage(DATA).free
    budget=ops.cfg(runtime())['budget']*M
    space=min(budget-used,free-32*M)
    if free<128*M:space=min(space,8*M)
    return dict(free=free,available=max(0,space),retained=len(set(files)-drop),budget=budget,
                estimate=files.get(good['id'],0) if good and mode=='full' else 0,
                blocked=free<(128 if mode=='full' else 48)*M or space<M)

def handle(method,args):
    def a(key,default=''):
        v=getattr(args,key,None)
        return str(v) if v is not None and v!='' else default
    os.makedirs(DATA,mode=0o700,exist_ok=True)
    s=os.lstat(DATA)
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o077: raise ValueError('DiskPeek data directory must be private (0700).')
    if method=='updates':
        if a('actionName')=='daily':raise ValueError('Scheduled task only.')
        return ops.module('updates').public(runtime(),a('actionName'),a('version'))
    if method=='operations' and a('operation') in ('index_check','index_repair'):
        repair=a('operation')=='index_repair'
        if repair and a('confirm')!='ISOLATE':raise ValueError('Confirm index isolation.')
        with c.lock(p('index-check.lock'),False):
            return health.inspect(runtime(),repair)
    # Read-only Docker I/O must not monopolize the panel lock. The worker
    # checks all references and immutable identifiers again before removal.
    inventory=None
    if method=='operations' and a('operation')=='wiz_check' and a('images')=='YES' and a('mode')=='advanced':
        inventory=ops.module('services').docker()
    with c.lock(p('api.lock'),False):
        alljobs=jobs()
        latest=alljobs[0] if alljobs else None
        if latest and latest['state'] in ACTIVE and time.time()-latest['created']>10:
            try:
                with c.lock(p('scan.lock'),False):
                    latest=c.read(p(latest['id']+'.json'))
                    if latest['state'] in ACTIVE:
                        latest.update(state='failed',reason='Process interrupted. Check Python and scan again.')
                        c.write(p(latest['id']+'.json'),latest)
                    alljobs[0]=latest
            except BlockingIOError:pass
        j=next((x for x in alljobs if x['id']==a('job')),None) if a('job') else latest
        if method=='bootstrap':
            for entry in alljobs:
                if entry.get('survey'):
                    try:entry['areas']=areas.local_details(runtime(),entry)
                    except (ValueError,sqlite3.Error,TypeError,KeyError,IndexError):
                        entry.update(state='failed',reason='Index unavailable. Run diagnostics in Settings.')
            return dict(standard=wizard.SAFE,rules={k:dict(standard=k in wizard.SAFE,retention=k in wizard.LOGS,action='review' if k not in wizard.SAFE else 'standard') for k in wizard.ORDER},limits={m:forecast(alljobs,m) for m in ('full','quick')},language=ops.module('locale_panel').language(),baseline=baseline(),emergency=emergency(),host=platform.node(),os=os_label(),measurements=c.read(p('measurements.json')) or [],roots=roots(),job=latest,usable=(usable(alljobs) or {}).get("id"),history=alljobs,
                services=[name for name,path in [('aaPanel','/www/server/panel'),('Docker','/var/run/docker.sock'),('Nginx','/www/server/nginx'),('PHP','/www/server/php'),('MariaDB / MySQL','/www/server/mysql'),('Redis','/www/server/redis')] if os.path.exists(path)])
        if method=='operations':
            if a('operation') in ('wiz_images','wiz_files','wiz_item','wiz_check'):pass
            elif a('operation').startswith('wiz_'):return wizard.handle(runtime(),j,a,inventory)
            if a('operation')=='baseline':
                if any(x['state'] in ACTIVE for x in alljobs):raise ValueError('Wait for scan completion.')
                if a('job') and (not j or j['state']!='done'):raise ValueError('Select a full scan.')
                c.write(p('baseline.json'),dict(id=a('job')))
                return dict(baseline=a('job'))
            if emergency() and a('operation') in ('verify','candidates','execute'):raise ValueError('Low plugin disk space. Leave 128 MiB free.')
            if a('operation') not in ('wiz_images','wiz_files','wiz_item','wiz_check','candidates','verify'):return ops.handle(runtime(),a,j)
        if method=='start_scan':
            if ops.busy(runtime()):raise ValueError('Plan running.')
            if latest and latest['state'] in ACTIVE:return latest
            root=a('root')
            if a('subdir'):
                if not j or j['state'] in ACTIVE:raise ValueError('Completed scan required.')
                # Avoid child sorting, sibling ranking and NSS user lookups
                # while holding api.lock. Only the indexed path is needed.
                with c.database(p(j['id']+'.db')) as db:
                    target=db.execute('select * from items where id=?',(int(a('subdir')),)).fetchone()
                    if not target or not target['dir']:raise ValueError('Select a directory.')
                    root=fullpath(db,j,target)
                m=mounts()
                if not os.path.isabs(root) or root==DATA or root.startswith(DATA+'/') or any(part in ('..','.') for part in root.split('/')) or any(x!='/' and (root==x or root.startswith(x+'/')) and m[x] not in LOCAL for x in m):
                    raise ValueError('Directory or mount unavailable.')
                os.close(open_dir(root))
            elif root not in [r['path'] for r in roots()]:raise ValueError('Choose an available scope.')
            exclusions=ops.cfg(runtime())['exclude']
            if any(root==x or root.startswith(x+'/') for x in exclusions):raise ValueError('Excluded scope.')
            mode='quick' if a('mode')=='quick' else 'full'
            if emergency() and mode=='full':raise ValueError('Emergency mode. Choose quick scan or free index disk space.')
            if shutil.disk_usage(DATA).free<48*M:raise ValueError('Insufficient index space. Previous results retained.')
            plan=forecast(alljobs,mode)
            if plan['blocked']:raise ValueError('Index budget exhausted. Increase the budget in Settings.')
            if plan['estimate']>plan['available'] and a('acceptPartial')!='YES':
                raise ValueError('Previous index exceeds available budget. Increase it in Settings or confirm a partial scan.')
            pinned=baseline()
            good=usable(alljobs)
            keep={pinned}
            if good:
                keep.add(good['id'])
                if mode=='quick':
                    prior=previous(good,alljobs)
                    if prior:keep.add(prior['id'])
            elif latest:keep.add(latest['id'])
            for old in alljobs:
                if old['id'] in keep:continue
                for ext in ('.json','.db','.db-journal','.stop','.inventory'):
                    try:os.unlink(p(old['id']+ext))
                    except FileNotFoundError:pass
            x=dict(id=uuid.uuid4().hex,root=root,wizard=True,exclusions=exclusions,mode=mode,state='queued',created=time.time(),categories={},count=0,bytes=0,skipped=0,errors=0,dirs=0,elapsed=0)
            c.write(p(x['id']+'.json'),x)
            exe=sys.executable
            if not os.path.basename(exe).startswith('python'):
                exe='/www/server/panel/pyenv/bin/python3'
            try:
                subprocess.Popen([exe,'-I','-B',os.path.join(HERE,'engine.py'),x['id']],cwd=DATA,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,close_fds=True)
            except OSError:
                x.update(state='failed',reason='Cannot start Python process.')
                c.write(p(x['id']+'.json'),x)
            return x
        if not j:raise ValueError('Result expired. Refresh list.')
        if method=='cancel_job' and j['state'] in ACTIVE: c.write(p(j['id']+'.stop'),True)
        if method in ('job_status','cancel_job'):
            if j.get('survey'):j['areas']=areas.local_details(runtime(),j)
            return j
    if method=='operations':
        if a('operation') in ('candidates','verify'):
            with c.lock(p('duplicates.lock'),False):
                return ops.handle(runtime(),a,j)
        if a('operation')=='wiz_check':
            # Validate potentially slow archives and service inventories without
            # holding the global API lock. Serialize only competing approvals.
            with c.lock(p('validation.lock'),False):
                return wizard.handle(runtime(),j,a,inventory)
        return wizard.handle(runtime(),j,a,inventory)
    if method in ('sites','docker_stats','compare','diagnostics'):
        service_spec=importlib.util.spec_from_file_location('diskpeek_services',os.path.join(HERE,'services.py'))
        services=importlib.util.module_from_spec(service_spec)
        service_spec.loader.exec_module(services)
        if method=='diagnostics':
            if ops.busy(runtime()) and a('operation') not in ('list','monitor','sample'):raise ValueError('Operation in progress.')
            spec=importlib.util.spec_from_file_location('diskpeek_diagnostics',os.path.join(HERE,'diagnostics.py'))
            module=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            import types
            with c.lock(p('review.lock'),False):
                return module.handle(types.SimpleNamespace(**globals()),services,j,a,usable(jobs()) or {'id':None})
        if method=='docker_stats':return ops.module('identity').decorate(runtime(),services.docker())
        if method=='sites':
            with c.database(p(j['id']+'.db')) as db:
                if a('site'):
                    with c.lock(p('wordpress.lock'),False):
                        return services.site_parts(db,j,int(a('site')))
                data=services.sites(db,j)
                prior=None if emergency() else previous(j,alljobs)
                if prior:
                    with c.database(p(prior['id']+'.db')) as old:
                        for site in data['rows']:
                            before=services.locate(old,j['root'],site['path'])
                            if before:site['delta']=site['size']-before['size']
                    data['since']=prior['created']
                return data
        if emergency():raise ValueError('Comparison paused until 128 MiB free on plugin disk.')
        if a('before') or a('after'):
            alljobs=[x for x in alljobs if x['id'] in (a('before'),a('after'))]
            if len(alljobs)!=2:raise ValueError('Select two available scans.')
        if len(alljobs)<2:raise ValueError('Run another full scan of the same scope.')
        new,old=alljobs[:2]
        with c.database(p(old['id']+'.db')) as db1,c.database(p(new['id']+'.db')) as db2:
            return services.compare(old,new,db1,db2,a('path'),max(0,int(a('page','0'))*50))
    if method=='report' and j['state'] in ('done','partial','cancelled') and j.get('disk'):return reports.make(runtime(),j,a)
    if method in ('browse','details'):return browse(j,a,method=='details')
    raise ValueError('Result not available yet.')

if __name__=='__main__':
    os.umask(0o077)
    job=sys.argv[1]
    if job=='update_job':
        ops.module('updates').worker(runtime(),sys.argv[2]);sys.exit(0)
    if job=='update':
        ops.module('updates').daily(runtime())
        sys.exit(0)
    if job=='tick':
        ops.tick(runtime());sys.exit(0)
    if job=='execute':
        ops.worker(runtime(),sys.argv[2]);sys.exit(0)
    if not re.fullmatch('[0-9a-f]{32}',job):sys.exit(1)
    with c.lock(p('scan.lock'),False):
        j=c.read(p(job+'.json'))
        if j and j['state']=='queued':
            try:
                os.nice(10)
                scan(j)
            except Exception as exc:
                j.update(state='failed',reason=str(exc) if isinstance(exc,ValueError) else 'Scan error: '+type(exc).__name__)
                c.write(p(job+'.json'),j)
