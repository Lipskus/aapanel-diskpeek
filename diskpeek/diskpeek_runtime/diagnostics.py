"""DiskPeek inventory. Reads scan indexes, never runs commands from scanned paths."""
import os, re, time, stat, sqlite3, platform, collections, contextlib, json, glob
PANEL='/www/server/panel'
LABELS={'panel':'aaPanel','web':'PHP and web','data':'Databases and Redis','system':'System','logs':'Logs','backup':'Backups','docker':'Docker'}
def processes():
    procs=[];deleted=[];opened=set();complete=True
    deadline=time.monotonic()+1.3
    for pid in os.listdir('/proc'):
        if not pid.isdigit():continue
        if time.monotonic()>deadline:complete=False;break
        prefix='/proc/'+pid
        try:
            exe=os.readlink(prefix+'/exe')
            cwd=os.readlink(prefix+'/cwd')
            if re.search(r'(php|nginx|redis|maria|mysql|postgres|httpd|apache|openlitespeed|python|node)',os.path.basename(exe),re.I):
                procs.append(dict(pid=pid,exe=exe,cwd=cwd))
            opened.add(exe)
            with os.scandir(prefix+'/fd') as fds:
                for f in fds:
                    if time.monotonic()>deadline:complete=False;break
                    try:
                        path=os.readlink(f.path)
                        if path.startswith('/'):opened.add(path)
                        if path.endswith(' (deleted)') and path.startswith('/') and len(deleted)<100:
                            s=f.stat()
                            if stat.S_ISREG(s.st_mode) and not s.st_nlink:deleted.append(dict(path=path,size=s.st_blocks*512,pid=pid,exe=os.path.basename(exe)))
                    except FileNotFoundError:pass
                    except OSError:complete=False
        except FileNotFoundError:pass
        except OSError:complete=False
    return procs,deleted,opened,complete

def monitoring():
    for path in [PANEL+'/data/system.db',PANEL+'/data/db/system.db']:
        if not os.path.isfile(path) or os.path.islink(path):continue
        try:
            with contextlib.closing(sqlite3.connect('file:'+path+'?mode=ro',uri=True,timeout=.3)) as db:
                db.execute('pragma query_only=ON')
                db.execute('pragma trusted_schema=OFF')
                end=time.monotonic()+2
                db.set_progress_handler(lambda:int(time.monotonic()>end),5000)
                free=db.execute('pragma freelist_count').fetchone()[0]*db.execute('pragma page_size').fetchone()[0]
                objs=db.execute("select name,type from sqlite_master where type in ('table','index') limit 300").fetchall()
                sizes={}
                try:sizes=dict(db.execute('select name,sum(pgsize) from dbstat group by name'))
                except sqlite3.Error:pass
                tables=sorted([dict(name=n,type=t,size=sizes.get(n)) for n,t in objs],key=lambda t:-(t['size'] or 0))
                retention=[]
                for name,typ in objs:
                    if typ!='table' or name not in ('process_top_list','system','network','diskio','cpu_mem'):continue
                    try:
                        fields={r[1] for r in db.execute('pragma table_info("'+name+'")')}
                        col=next((x for x in ('addtime','timestamp','time','created_at') if x in fields),None)
                        if not col:continue
                        sql='select min(t),max(t),count(t),'+','.join('sum(t<'+str(int(time.time()-n*86400))+')' for n in (7,14,30))+' from (select case when typeof('+col+') in ("integer","real") then '+col+' else cast(strftime(\'%s\','+col+') as integer) end t from "'+name+'")'
                        r=db.execute(sql).fetchone()
                        if r[2] and 946684800<r[0]<=r[1]<time.time()+86400:retention.append(dict(name=name,start=r[0],end=r[1],count=r[2],older=list(r[3:])))
                    except sqlite3.Error:pass
                return dict(path=path,free=free,tables=tables,retention=retention,size=os.stat(path).st_size)
        except (sqlite3.Error,OSError):pass
    return None

def analyze(e,services,j,db):
    procs,deleted,opened,complete=processes()
    bindings=collections.defaultdict(list)
    for path in glob.glob(PANEL+'/vhost/nginx/*.conf')[:1000]:
        try:
            if os.path.islink(path) or not os.path.isfile(path):continue
            with open(path,'rb') as f:raw=f.read(131072)
            for version in set(re.findall(rb'(?:enable-php-|php-cgi-)([0-9]{2,3})(?:\.conf|\.sock)',re.sub(rb'#[^\n]*',b'',raw))):
                bindings[version.decode()].append(os.path.basename(path)[:-5])
        except OSError:pass
    groups={key:[] for key in LABELS}
    indexed=set();root=j['root']
    def add(group,r,label,reason='Protected data',action='',risk='Protected',path=None):
        if not r or (group,r['id']) in indexed:return
        indexed.add((group,r['id']))
        path=path or e.fullpath(db,j,r)
        active=[x for x in procs if x['exe']==path or x['exe'].startswith(path+'/') or x['cwd']==path or x['cwd'].startswith(path+'/')]
        if active or path in opened:
            reason='Active process or open file. '+reason
            if action=='Quarantine':action='';risk='Protected'
        groups[group].append(dict(key=group+'-'+str(r['id']),id=r['id'],path=path,name=r['name'],dir=r['dir'],size=r['size'],n=r['n'],mtime=r['mtime'],label=label,reason=reason,action=action,risk=risk,service=LABELS[group],group=group,active=active[:10]))
    def find(path):return services.locate(db,root,path)
    def children(path):
        parent=find(path)
        if not parent:return []
        return db.execute('select * from items where parent=? order by size desc limit 200',(parent['id'],)).fetchall()
    for path in [PANEL,'/www/Recycle_bin','/.Recycle_bin','/www/server/php','/etc/php','/www/server/nginx','/www/server/apache','/www/server/openlitespeed','/usr/local/lsws','/etc/nginx','/www/server/mysql','/www/server/data','/var/lib/mysql','/var/lib/postgresql','/var/lib/redis','/www/server/redis','/var/log/journal','/var/cache/apt/archives','/var/cache/dnf','/usr/local/lib/node_modules','/www/server/nodejs','/www/server/python_manager']:
        panel=path.startswith(PANEL) or 'Recycle' in path
        group='panel' if panel else 'web' if any(k in path for k in ('php','nginx','apache','litespeed','lsws')) else 'data' if any(k in path for k in ('mysql','postgres','redis','/server/data')) else 'system'
        row=find(path)
        if not row:continue
        kind='Installation' if group!='system' else 'Runtime'
        if path in ['/www/server/data','/var/lib/mysql','/var/lib/postgresql','/var/lib/redis']:kind='Data'
        if 'Recycle' in path:kind='Trash'
        if '/cache/' in path:kind='Package cache'
        if path.endswith('/journal'):kind='System log'
        add(group,row,kind,'Verify with system tools' if kind in ('Package cache','System log') else 'Protected service location','Overview' if kind in ('Package cache','System log') else '','Manual' if kind in ('Package cache','System log') else 'Protected')
        if group=='system' or kind=='Trash':continue
        for child in children(path):
            if not child['dir']:continue
            n=child['name']
            k={'src':'Sources and builds','pyenv':'Panel Python','logs':'Logs','conf':'Configuration','etc':'Configuration','data':'Data','bin':'Binaries','sbin':'Binaries','lib':'Libraries','test':'Tests','mysql-test':'Tests'}.get(n,'Installation component')
            if path in ('/etc/php','/www/server/php'):
                k='PHP '+(n[0]+'.'+n[1:] if len(n)==2 and n.isdigit() else n)
                for sub in children(path+'/'+n):
                    if sub['name'] in ('src','etc','bin','lib','sbin'):add('web',sub,k+' · '+sub['name'],'Possible PHP dependencies')
            if kind=='Data':k='Data directory'
            add(group,child,k)
    for path in ['/boot','/lib/modules','/usr/lib/modules','/usr/src','/usr/lib','/opt','/www/server']:
        for r in children(path):
            n=r['name'].lower()
            if n.startswith(('vmlinuz-','initrd.img-','linux-headers-')) or path.endswith('/modules') and n[:1].isdigit():
                add('system',r,'Active kernel' if platform.release() in n else 'Kernel / modules','Check versions and dependencies with the package manager. No automatic changes.')
            elif n.startswith(('python','node','venv')):add('system',r,'Runtime','Missing process does not rule out usage.')
            elif 'redis' in n and 'bak' in n:
                has=any(q['name'].lower().endswith(('.aof','.rdb')) for q in children(path+'/'+r['name']))
                add('data',r,'Backup contains data' if has else 'Redis backup','Redis backup protected')
    old=next((x for x in e.jobs() if x['created']<j['created'] and x['root']==root and x['state']==j['state']=='done' and j['disk'].get('device') and x['disk'].get('device')==j['disk']['device']),None)
    def log_delta(prev,path,r):
        par=services.locate(prev,root,os.path.dirname(path))
        if not par:return None
        before=prev.execute('select size from items where parent=? and name=? and dir=0',(par['id'],r['name'])).fetchone()
        return r['size']-before[0] if before else None
    with e.c.database(e.p(old['id']+'.db')) if old else contextlib.nullcontext() as prev:
        for r in db.execute("select * from items where dir=0 and (kind='Logs' or name like '%.err' or name like '%.log.%') order by size desc limit 250"):
            path=e.fullpath(db,j,r)
            archive=bool(re.search(r'\.(gz|xz|bz2|zst|\d+)$',path))
            rotated=archive or bool(db.execute('select 1 from items where parent=? and name>=? and name<? limit 1',(r['parent'],r['name']+'.',r['name']+'/')).fetchone())
            add('logs',r,'Log archive' if archive else 'Log','Rotation files detected. Check retention.' if rotated else 'Check source and rotation. Do not truncate active logs.','Overview','Manual',path)
            groups['logs'][-1].update(rotated=rotated,delta=log_delta(prev,path,r) if old else None,interval=int(j['created']-old['created']) if old else None)
    for r in db.execute("""select * from items where dir=0 and (name in ('system.db','ibdata1','redis-server','redis.conf','mysqld','mariadbd','nginx','php-fpm','httpd','php','my.cnf') or name like '%.rdb' or name like '%.aof' or name like 'ib_logfile%' or name like 'mysql-bin.%' or name like '%.ibd') order by size desc limit 300"""):
        path=e.fullpath(db,j,r);n=r['name']
        if n=='system.db' and path.startswith(PANEL+'/'):
            add('panel',r,'Monitoring','Check aaPanel retention. Free SQLite pages do not automatically shrink the file.','Overview','Manual')
        elif n in ('nginx','php-fpm','httpd','php'):add('web',r,'Binary')
        else:add('data',r,'Redis data' if n.endswith(('.rdb','.aof')) else 'Configuration' if n.endswith(('.conf','.cnf')) else 'Binary' if n in ('redis-server','mysqld','mariadbd') else 'Data and logs')
    for r in db.execute("""select * from items where dir=0 and (kind='Backups' or name like '%.tar.gz' or name like '%.zip' or name like '%.bak' or name like '%.sql.gz' or name like '%.part' or name like '%.crdownload') order by size desc limit 300"""):
        path=e.fullpath(db,j,r)
        if path.startswith(('/var/cache/apt/archives/','/root/.cache/composer/','/root/.cache/pip/')) or '/.cache/composer/files/' in path:continue
        temporary=path.endswith(('.part','.crdownload')) and path.startswith(('/www/wwwroot/','/home/','/tmp/')) and r['mtime']<time.time()-e.ops.cfg(e)['minAge']*86400 and r['kind']!='Backups'
        if temporary:add('backup',r,'Incomplete download','Check ownership and transfer state. Inspect manually.','Overview','Manual')
        else:add('backup',r,'Backup or archive','Check availability and test restoration before removal.')
    for obj in groups['web']:
        match=re.search(r'/www/server/php/(\d+)(?:/|$)',obj['path'])
        if match:obj['domains']=bindings.get(match[1],[])
    for values in groups.values():values.sort(key=lambda r:-r['size'])
    return dict(groups=groups,kernel=platform.release(),processes=procs[:150],deleted=deleted,complete=complete,ts=time.time())

def log_sample(e,row):
    path=row['path']
    if not path.startswith(('/var/log/','/www/wwwlogs/','/www/server/panel/logs/')) or not path.lower().endswith(('.log','.err','/syslog','/messages')):
        raise ValueError('Samples are limited to regular logs in supported locations.')
    # Never return a log line. Read at most 64 KiB from each end.
    try:
        folder=e.open_dir(os.path.dirname(path))
        try:
            name=os.path.basename(path)
            st=os.stat(name,dir_fd=folder,follow_symlinks=False)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError('Unsupported file type.')
            fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=folder)
            try:
                cur=os.fstat(fd)
                if cur.st_ino!=st.st_ino or cur.st_dev!=st.st_dev or not stat.S_ISREG(cur.st_mode):raise ValueError('File changed.')
                first=os.pread(fd,65536,0);last=os.pread(fd,65536,max(0,cur.st_size-65536))
            finally:os.close(fd)
        finally:os.close(folder)
    except OSError:raise ValueError('Log unavailable.')
    stamp=re.compile(rb'\b20\d\d-\d\d-\d\d[T ]\d\d:\d\d:\d\d\b')
    dates=stamp.findall(first);ends=stamp.findall(last)
    buckets=collections.Counter()
    for line in last.lower().splitlines():
        for word,label in [(b'access denied','Access denied'),(b'aborted connection','Disconnected'),(b'not found','Missing resource'),(b'timeout','Timeout'),(b'error','Error'),(b'warn','Warning')]:
            if word in line:buckets[label]+=1;break
        else:buckets['Other']+=1
    return dict(first=dates[0].decode() if dates else None,last=ends[-1].decode() if ends else None,groups=dict(buckets))

def handle(e,services,j,a,latest):
    c=e.c;p=e.p;now=time.time();op=a('operation','list')
    if j['state'] not in ('done','partial','cancelled'):raise ValueError('Wait for scan results to be saved.')
    if op=='monitor':raise ValueError('Monitoring schema inspection retired.')
    cache=p(j['id']+'.inventory')
    inv=c.read(cache)
    if not inv or inv.get('classification')!=21 or op=='refresh':
        with c.database(p(j['id']+'.db')) as db:inv=analyze(e,services,j,db)
        inv['classification']=21
        c.write(cache,inv)
    rows={r['key']:r for group in inv['groups'].values() for r in group}
    if op=='sample':
        row=rows.get(a('key'))
        if not row or row['group']!='logs' or a('consent')!='YES':raise ValueError('Consent required to sample logs.')
        return dict(sample=log_sample(e,row))
    statepath=p('cleanup.json')
    state=c.read(statepath) or dict(protected=[],later={},audit=[])
    cutoff=now-e.ops.cfg(e)['auditDays']*86400
    state['audit']=[x for x in state['audit'] if x['ts']>=cutoff]
    version=state.get('revision',0)
    def guarded(path):return any(path==x or path.startswith(x.rstrip('/')+'/') for x in state['protected'])
    if op not in ('list','refresh'):
        if latest['id']!=j['id']:raise ValueError('Current full scan required.')
        if a('version')!=str(version):raise ValueError('Rules changed. Refresh.')
        key=a('key')
        if op in ('protect','defer'):
            if key not in rows:raise ValueError('Unknown object.')
            key=rows[key]['path']
            if op=='protect':
                if key not in state['protected']:state['protected'].append(key)
            else:state['later'][key]=now+86400*(30 if a('days')=='30' else 7)
        elif op=='unprotect':state['protected']=[s for s in state['protected'] if s!=key]
        elif op=='restore_tip':state['later'].pop(key,None)
        else:raise ValueError('Unsupported operation.')
        version+=1
        state.pop('plans',None)
        state['revision']=version
        action={'defer':'Deferral','protect':'Protection','unprotect':'Protection disabled','restore_tip':'Resume'}[op]
        state['audit'].insert(0,dict(ts=now,action=action,status=key,actor='UID 1',job=j['id'],paths=[key],results=[action]))
        state['audit']=state['audit'][:250]
        c.write(statepath,state)
    for row in rows.values():
        row['protected']=guarded(row['path'])
        row['deferred']=any(t>now and (row['path']==key or row['path'].startswith(key.rstrip('/')+'/')) for key,t in state['later'].items())
    return dict(**inv,job=j["id"],version=version,audit=state['audit'],protected=state['protected'],later=[key for key,v in state['later'].items() if v>now],editable=latest['id']==j['id'],now=time.time())
