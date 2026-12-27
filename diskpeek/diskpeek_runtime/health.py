"""Private index checks, reversible isolation, bounded discovery of local service roots."""
import os,stat,re,json,sqlite3,time,glob,uuid,shutil

def discovery():
    roots={}
    paths=['/www/server/panel/data/backup_path.pl','/www/server/panel/data/mysql_dir.pl','/etc/nginx/nginx.conf','/www/server/nginx/conf/nginx.conf','/etc/my.cnf','/etc/mysql/my.cnf','/etc/docker/daemon.json']
    for pat in ('/www/server/panel/vhost/nginx/*.conf','/etc/nginx/conf.d/*.conf','/etc/mysql/*/*.cnf'):
        paths.extend(glob.glob(pat)[:250])
    def add(path,area,part):
        if not isinstance(path,str) or not re.fullmatch('/[a-zA-Z0-9_./+-]{3,512}',path) or os.path.normpath(path)!=path.rstrip('/') or path.rstrip('/') in ('/www','/usr','/var','/home','/root','/opt','/etc','/tmp'):return
        roots[path.rstrip('/')+'/']=(area,part)
    for path in paths:
        try:
            s=os.lstat(path)
            if not stat.S_ISREG(s.st_mode) or s.st_uid or s.st_mode&0o022 or s.st_size>524288:continue
            with os.fdopen(os.open(path,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY),'r',errors='replace') as f:raw=f.read(524289)
            if path.endswith('.json'):add(json.loads(raw).get('data-root'),'docker','Nonstandard storage')
            elif path.endswith('/backup_path.pl'):add(raw.strip(),'backup','aaPanel backups')
            elif path.endswith('/mysql_dir.pl'):add(raw.strip(),'db','Database data')
            elif path.endswith('.cnf'):
                for x in re.findall(r'(?mi)^\s*datadir\s*=\s*([^#;\s]+)',raw):add(x,'db','Database data')
            else:
                for x in re.findall(r'(?m)^\s*(?:proxy|fastcgi|uwsgi|scgi)_cache_path\s+([^;\s]+)',raw):add(x,'web','Nginx cache')
        except (OSError,ValueError,AttributeError):pass
    return dict(sorted(roots.items(),key=lambda x:-len(x[0])))
def inspect(e,repair=False):
    if any(x['state'] in e.ACTIVE for x in e.jobs()) or e.ops.busy(e):raise ValueError('Wait for completion.')
    def fingerprint(key):
        result=[]
        for ext in ('.json','.db','.db-wal','.db-shm','.db-journal','.inventory'):
            try:s=os.lstat(e.p(key+ext))
            except FileNotFoundError:result.append(None)
            else:result.append((s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns))
        return result
    rows=[]
    for f in os.listdir(e.DATA):
        if not re.fullmatch('[a-f0-9]{32}\\.json',f):continue
        key=f[:-5];bad=False
        before=fingerprint(key) if repair else None
        try:
            meta=e.c.read(e.p(f))
            if not isinstance(meta,dict) or meta.get('id')!=key or not isinstance(meta.get('created'),(float,int)) or not isinstance(meta.get('root'),str) or 'state' not in meta:raise ValueError()
            with e.c.database(e.p(key+'.db')) as db:
                if db.execute('pragma quick_check').fetchone()[0]!='ok':raise ValueError()
                db.execute('select id,name,parent,kind from items limit 1')
                if meta['state']=='done' and (not db.execute('select 1 from items where id=1 and dir=1').fetchone() or db.execute('select 1 from items where parent>=id limit 1').fetchone()):raise ValueError()
        except (ValueError,sqlite3.DatabaseError) as err:
            if isinstance(err,sqlite3.OperationalError) and 'no such' not in str(err):raise ValueError('Index unavailable. Repeat diagnostics.')
            bad=True
        status='Damaged or incomplete' if bad else 'OK'
        if repair and bad:
            with e.c.lock(e.p('api.lock'),False):
                if any(x['state'] in e.ACTIVE for x in e.jobs()) or e.ops.busy(e) or before!=fingerprint(key):
                    raise ValueError('Index unavailable. Repeat diagnostics.')
                dest=e.p('isolated-'+uuid.uuid4().hex)
                os.mkdir(dest,0o700)
                for ext in ('.json','.db','.db-wal','.db-shm','.db-journal','.inventory'):
                    path=e.p(key+ext)
                    if os.path.lexists(path):os.replace(path,os.path.join(dest,key+ext))
                if e.baseline()==key:e.c.write(e.p('baseline.json'),{})
                status='Isolated · '+os.path.basename(dest)
        rows.append(dict(id=key,status=status,bad=bad and not repair))
    return dict(rows=rows,free=shutil.disk_usage(e.DATA).free)
def growth(e,j):
    old=e.previous(j,e.jobs())
    if not old:return []
    seconds=max(1,int(j['created']-old['created']))
    result=[]
    try:
        with e.c.database(e.p(j['id']+'.db')) as db,e.c.database(e.p(old['id']+'.db')) as prev:
            svc=e.ops.module('services')
            for r in db.execute("SELECT * FROM items WHERE dir=0 AND size>=1048576 AND (kind IN ('Logs','Database logs') OR name LIKE '%.log' OR name LIKE '%.err') ORDER BY size DESC LIMIT 500"):
                path=e.fullpath(db,j,r)
                par=svc.locate(prev,j['root'],os.path.dirname(path))
                if not par:continue
                before=prev.execute('select size from items where parent=? and name=? and dir=0',(par['id'],r['name'])).fetchone()
                if not before:continue
                delta=r['size']-before[0]
                if delta>=1048576 and delta*86400>=10485760*seconds:result.append(dict(id=r['id'],path=path,delta=delta,seconds=seconds))
    except (ValueError,sqlite3.Error):return []
    return sorted(result,key=lambda r:-r['delta'])[:10]
