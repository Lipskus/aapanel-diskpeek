"""Plan derived exclusively from local scan IDs and live Docker inventory."""
import os, stat, time, json, re, fcntl, contextlib, uuid, struct, hashlib
from urllib.parse import unquote

LABELS={'apt':'APT packages','web':'Expired web cache','temp':'Temporary files','docker':'Docker image','logs':'Archived logs','backup':'Old backups','hold':'Interrupted downloads'}
LABELS.update(man='Man page cache',pip='pip packages',composer='Composer archives',npm='npm logs',panel='aaPanel logs',crash='systemd dumps')
LABELS.update(aptcache='APT cache',piphttp='pip HTTP cache',metadata='Composer metadata',pyc='Stale Python cache',build='Build leftovers',dbarchive='Archived database logs',journal='systemd journals',rotate='Log rotation')
LABELS['account']='User cache'
SAFE=('apt','web','temp','man','aptcache','piphttp','metadata')
LOGS=('logs','panel','npm','dbarchive','journal','rotate')
def retention(a):
    policy=dict(days=int(a('days','90')),keep=int(a('keep','3')),backupDays=int(a('backupDays','30')),journalDays=int(a('journalDays','30')))
    for k,v in policy.items():require(v in ((1,3,5,10) if k=='keep' else (7,14,30,60,90,180,365)),'Invalid retention.')
    return policy
ORDER=(*SAFE,'hold','pip','composer','npm','panel','crash','docker','logs','backup','dbarchive','pyc','build','account','journal','rotate')
APT='/var/cache/apt/archives'
STATUS='/var/lib/dpkg/status'
RULES=[
 ('account',r'/home/[A-Za-z0-9_-]+/(?:\.cache/pip/wheels/(?:[a-f0-9]{2}/){3}[a-f0-9]{16,64}/[a-zA-Z0-9_+.-]+\.whl|\.(?:cache/composer|composer/cache)/files/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+/[a-f0-9]{32,64}\.zip|\.npm/_logs/\d{4}-\d{2}-\d{2}T[0-9_.-]+Z-debug(?:-\d+)?\.log|(?:\.cache/yarn/v6/\.tmp|\.pnpm-store/v\d+/tmp|\.local/share/pnpm/store/v\d+/tmp)/[a-f0-9]{16,64}\.tgz)',90),
 ('aptcache',r'/var/cache/apt/(?:src)?pkgcache\.bin',30),
 ('piphttp',r'/root/\.cache/pip/http-v2/(?:[a-f0-9]/){5}[a-f0-9]{56}\.body',30),
 ('metadata',r'/root/\.(?:cache/composer|composer/cache)/repo/[A-Za-z0-9_.-]+/(?:provider-[A-Za-z0-9_$.+-]+|packages|packages-[A-Za-z0-9_.-]+)\.json',30),
 ('pyc',r'/(?:www/server/panel|usr/local/lib/python3\.\d+|opt)/(?:[A-Za-z0-9_.+-]+/){0,16}__pycache__/([A-Za-z0-9_]+)\.(cpython-[0-9]+)(?:\.opt-[12])?\.pyc',30),
 ('build',r'/www/server/(?:php/\d{2,3}/src|nginx/objs|(?:src|source)/(?:php|nginx)-[0-9.]+)/(?:[A-Za-z0-9_+-]+/){0,12}[A-Za-z0-9_+-]+\.o',90),
 ('dbarchive',r'/(?:www/server/data|var/log/(?:mysql|mariadb)|www/server/mysql/logs)/[a-zA-Z0-9_.-]+\.(?:err|log)(?:\.\d+|[-.]\d{4}-?\d{2}-?\d{2})\.(?:gz|xz|zst)',90),
 ('man',r'/var/cache/man/(?:[A-Za-z0-9_@.-]+/)?cat[1-9]/[a-zA-Z0-9_.+-]+\.[1-9][a-z]*\.gz',30),
 ('pip',r'/root/\.cache/pip/wheels/(?:[a-f0-9]{2}/){3}[a-f0-9]{16,64}/[a-zA-Z0-9_+.-]+\.whl',90),
 ('composer',r'/root/\.(?:cache/composer|composer/cache)/files/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+/[a-f0-9]{32,64}\.zip',90),
 ('npm',r'/root/\.npm/_logs/\d{4}-\d{2}-\d{2}T[0-9_.-]+Z-debug(?:-\d+)?\.log',90),
 ('panel',r'/www/server/panel/logs/[a-zA-Z0-9_.-]+\.(?:log|err)(?:\.\d+|[-.]\d{4}-?\d{2}-?\d{2})\.(?:gz|xz|zst)',90),
 ('crash',r'/var/lib/systemd/coredump/core\.[A-Za-z0-9_.-]+\.\d+\.[0-9a-f]{32}\.\d+\.\d+\.zst',90),
 ('apt',r'/var/cache/apt/archives/([a-z0-9][a-z0-9+.-]*)_([^/]+)_([a-z0-9-]+)\.deb',7),
 ('web',r'/(?:var/cache/nginx|www/server/nginx/(?:proxy_cache_dir|proxy_cache|fastcgi_cache|cache))/(?:[a-zA-Z0-9_-]+/){0,4}[a-f0-9]{32}',14),
 ('temp',r'/(?:var/)?tmp/apt\.(?:conf|sig|data|key|state|list|config)\.[a-zA-Z0-9]{6}',14),
 ('logs',r'/(?:var/log/(?:nginx|apache2)|www/wwwlogs)/[a-zA-Z0-9_.-]+\.(?:log|err)(?:\.\d+|[-.]\d{4}-?\d{2}-?\d{2})\.(?:gz|xz|zst)',90),
 ('backup',r'/www/backup/site/(?:[a-zA-Z0-9_.-]+/)?([a-zA-Z0-9][a-zA-Z0-9_.-]*?[_-])(?:20\d\d[-_]?\d\d[-_]?\d\d[_-]\d\d[-_]?\d\d[-_]?\d\d)(?:_[a-zA-Z0-9]+)?\.(tar\.gz|tgz|zip)',30)]
RULES=[(k,re.compile(expr),age) for k,expr,age in RULES]
def kind(path):
    if path.startswith(('/var/cache/','/home/','/opt/','/usr/local/lib/python','/www/server/','/tmp/','/var/tmp/','/www/backup/site/','/var/log/','/www/wwwlogs/','/root/.','/var/lib/systemd/coredump/','/www/server/panel/logs/','/www/server/nginx/')):
        for k,r,_ in RULES:
            match=r.fullmatch(path)
            if match:
                if k=='pyc':
                    import sys
                    if match[2]!=sys.implementation.cache_tag:return ''
                return k
    return ''
def require(ok,why):
    if not ok:raise ValueError(why)
def capacity(e,j):
    fd=e.open_dir(j['root'])
    try:
        cap=e.capacity(fd)
        require(cap['device']==j['disk']['device'],'Disk changed.')
        return cap
    finally:os.close(fd)
def installed():
    packages=set()
    try:
        with open(STATUS,encoding='utf8',errors='replace') as f:
            for block in f.read().split('\n\n'):
                info=dict(line.split(': ',1) for line in block.splitlines() if not line.startswith(' ') and ': ' in line)
                if info.get('Status')=='install ok installed':
                    packages.add(tuple(info.get(n) for n in ('Package','Version','Architecture')))
    except OSError:pass
    return packages
@contextlib.contextmanager
def apt_lock(e):
    folder=e.open_dir(APT)
    try:fd=os.open('lock',os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=folder)
    finally:os.close(folder)
    try:
        s=os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid==os.geteuid() and s.st_nlink==1,'Untrusted APT lock.')
        fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    finally:os.close(fd)
def header(fd,name,count):
    f=os.open(name,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY,dir_fd=fd)
    try:
        require(stat.S_ISREG(os.fstat(f).st_mode),'Not a regular file.')
        return os.read(f,count)
    finally:os.close(f)
def validate_content(k,fd,name,s,match,pattern,packages,keep=3):
    if k=='account':
        if name.endswith('.tgz'):require(header(fd,name,3)==b'\x1f\x8b\x08','Unknown cache compression.')
        elif not name.endswith('.log'):require(header(fd,name,4)==b'PK\x03\x04','Unknown cache archive.')
    elif k=='aptcache':
        require(s.st_size>=1024 and len(header(fd,name,16))==16,'Incomplete APT cache.')
    elif k=='piphttp':
        require(header(fd,name,4)==b'PK\x03\x04','HTTP response is not a wheel archive.')
    elif k=='metadata':
        require(header(fd,name,64).lstrip().startswith(b'{'),'Unrecognized repository metadata.')
    elif k=='build':
        h=header(fd,name,18)
        require(len(h)==18 and h.startswith(b'\x7fELF') and h[5]==1 and h[16:18]==b'\x01\0','Not a relocatable ELF object.')
    elif k=='pyc':
        import sys,importlib.util
        h=header(fd,name,16)
        require(len(h)==16 and match[2]==sys.implementation.cache_tag and h[:4]==importlib.util.MAGIC_NUMBER and h[4:8]==bytes(4),'Different interpreter or Python cache format.')
        try:src=os.stat('../'+match[1]+'.py',dir_fd=fd,follow_symlinks=False)
        except FileNotFoundError:raise ValueError('Python source missing.')
        require(stat.S_ISREG(src.st_mode) and src.st_uid==s.st_uid and not src.st_mode&0o022 and src.st_size>0,'Untrusted Python source owner, size or permissions.')
        require(struct.unpack('<II',h[8:])!=(int(src.st_mtime)&0xffffffff,src.st_size&0xffffffff),'Current Python cache · source time and size match.')
        require(src.st_mtime>s.st_mtime,'No newer source verified for Python.')
    elif k=='apt':
        require(tuple(unquote(x) for x in match.groups()) in packages and header(fd,name,21).startswith(b'!<arch>\ndebian-binary'),'Installed package version not verified.')
    elif k=='web':
        data=header(fd,name,32)
        require(len(data)==32 and struct.calcsize('P')==8,'Unsupported cache format.')
        version,expires,update,stale=struct.unpack('=4Q',data)
        require(version==5 and 946684800<expires and expires+max(update,stale)<time.time()-14*86400,'Nginx expiration unverified.')
    elif k=='temp':
        require(s.st_size<=1024**2,'Unexpected working file size.')
    elif k in ('pip','composer'):
        require(header(fd,name,4)==b'PK\x03\x04','ZIP archive not recognized.')
    elif k=='crash':
        require(header(fd,name,4)==b'\x28\xb5\x2f\xfd','Zstandard dump not recognized.')
    elif k in ('logs','panel','dbarchive','man'):
        if name.endswith(('.xz','.zst')):
            magic=b'\xfd7zXZ\x00' if name.endswith('.xz') else b'\x28\xb5\x2f\xfd'
            require(header(fd,name,len(magic))==magic,'Unrecognized compression.')
            return
        require(header(fd,name,3)==b'\x1f\x8b\x08','Not a gzip archive.')
    elif k=='backup':
        magic=b'PK\x03\x04' if name.endswith('.zip') else b'\x1f\x8b\x08'
        require(header(fd,name,len(magic))==magic,'Unknown archive format.')
        newer=0
        with os.scandir(fd) as entries:
            for x in entries:
                other=pattern.fullmatch(os.path.join(os.path.dirname(match.string),x.name))
                if not other or other[1]!=match[1] or other[2]!=match[2]:continue
                t=x.stat(follow_symlinks=False)
                if stat.S_ISREG(t.st_mode) and t.st_nlink==1 and t.st_uid==s.st_uid and not t.st_mode&0o7133 and t.st_size>1024 and s.st_mtime<t.st_mtime<time.time()-86400 and header(fd,x.name,len(magic))==magic:
                    newer+=1
                    if newer>=keep:break
        require(newer>=keep,'Too few newer archives in series · keep %d.'%keep)
def process_state(e):
    _,_,opened,complete=e.ops.module('diagnostics').processes()
    require(complete,'Incomplete open-file check. File operations blocked.')
    return opened
def check_file(e,r,opts,opened,pkgs,remove=False,state=None):
    path=r['path'];k=r['group'];ops=e.ops
    require(path==os.path.normpath(path) and not any(ord(t)<32 for t in path) and not any(x.startswith('.') and not (k=='account' and x in ('.cache','.npm','.composer','.local','.tmp','.pnpm-store')) and not (k in ('pip','composer','npm','piphttp','metadata') and x in ('.cache','.composer','.npm')) for x in path.split('/')),'Invalid path.')
    if state is None:state=e.c.read(e.p('cleanup.json')) or {}
    require(path not in opened,'File open by a process.')
    require(not any(path==x or path.startswith(x.rstrip('/')+'/') for x in opts['exclude']+state.get('protected',[])),'Protected or excluded path.')
    require(not any(t>time.time() and (path==key or path.startswith(key.rstrip('/')+'/')) for key,t in state.get('later',{}).items()),'Deferred until later.')
    require(k==kind(path) and k,'Unknown rule.')
    _,pattern,age=next(z for z in RULES if z[0]==k)
    policy=r.get('policy',{})
    if k in LOGS:age=policy.get('days',90)
    if k=='backup':age=policy.get('backupDays',30)
    user=ops.module('accounts').owner(path) if k=='account' else None
    delegated=None;serviceParent=False
    if k in ('web','man','logs'):
        import pwd
        allowed={'man'} if k=='man' else {'www','www-data','nginx','apache'}
        try:
            candidate=pwd.getpwuid(os.lstat(path).st_uid)
            if candidate.pw_name in allowed and candidate.pw_uid and candidate.pw_gid:delegated=candidate
        except KeyError:pass
    fd=os.open('/',e.FLAGS)
    try:
        for level,part in enumerate(os.path.dirname(path).split('/')):
            if not part:continue
            nxt=os.open(part,e.FLAGS,dir_fd=fd);os.close(fd);fd=nxt
            st=os.fstat(fd)
            okOwner=st.st_uid==user.pw_uid if user and level>=2 else st.st_uid in (0,os.geteuid())
            folder='/'.join(path.split('/')[:level+1])
            if delegated and (level>=3 or folder=='/www/wwwlogs') and st.st_uid==delegated.pw_uid and folder!='/www/server/nginx':okOwner=True;serviceParent=True
            if not okOwner or not (not st.st_mode&0o022 or (folder=='/var/log' and ops.module('maintenance').syslog_dir(st)) or (k=='temp' and st.st_mode&stat.S_ISVTX)):
                reason='owner mismatch' if not okOwner else 'group or world writable'
                raise ValueError('Untrusted directory permissions · level %d · %s · mode %04o.'%(level,reason,stat.S_IMODE(st.st_mode)))
        if serviceParent:require(os.fstat(fd).st_uid==delegated.pw_uid,'Untrusted service directory.')
        name=os.path.basename(path)
        s=os.stat(name,dir_fd=fd,follow_symlinks=False)
        require(stat.S_ISREG(s.st_mode) and s.st_nlink==1,'File type or extra links.')
        require(s.st_uid==((user or delegated).pw_uid if user or delegated else os.geteuid()) and not s.st_mode&0o7133,'Untrusted owner or permissions.')
        require(s.st_mtime<time.time()-age*86400,'Too recent · threshold %d days.'%age)
        require([ops.stamp(s),ops.parentstamp(fd)]==r['baseline'] and r['size']==s.st_blocks*512,'File or directory changed since scanning.')
        validate_content(k,fd,name,s,pattern.fullmatch(path),pattern,pkgs,policy.get('keep',3))
        if remove:
            if k=='backup':
                e.ops.module('integrity').verify(fd,name,pattern,path,policy['keep'],ops)
            if k=='backup':require(path not in process_state(e),'File opened during checks.')
            require(ops.stamp(os.stat(name,dir_fd=fd,follow_symlinks=False))==r['identity'],'File replaced.')
            if user or serviceParent:ops.module('accounts').unlink(fd,name,s,user or delegated)
            else:os.unlink(name,dir_fd=fd)
    finally:os.close(fd)
def disposition(why):
    if why.startswith(('Different interpreter','No newer source verified','Current Python cache','File open')):return 'needed'
    if why.startswith(('Too recent','Too few newer','Protected path','Deferred','File type or extra','Linked container','Protected ID','Tag or image','Image has multiple')):return 'protected'
    return 'unknown'

def files(e,j,opts,reasons=None,policy=None,page=None,ids=None):
    rows=[];skipped=0;notes=[]
    if reasons is None:reasons={}
    if (j.get('survey') or {}).get('revision')!=14:return [],0,['Run a new full scan.']
    with e.c.database(e.p(j['id']+'.db')) as db:
        sql='SELECT i.*, v.identity FROM verified v JOIN items i ON i.id=v.id'
        if ids is not None:
            sql+=' WHERE v.id IN ('+','.join('?' for _ in ids)+')'
            records=db.execute(sql,ids)
        elif page is not None:
            records=db.execute(sql+' WHERE v.id>? ORDER BY v.id LIMIT 301',(page['cursor'],))
        else:records=db.execute(sql+' ORDER BY v.id')
        try:opened=process_state(e);issue=None
        except ValueError as exc:opened=set();issue=str(exc)
        state=e.c.read(e.p('cleanup.json')) or {}
        last=e.c.read(e.p('execution.json')) or {}
        removed={x.get('path') for x in last.get('steps',[]) if last.get('job')==j['id'] and x.get('status')=='Done'}
        pkgs=None;deadline=time.monotonic()+4
        for num,x in enumerate(records):
            if page is not None:
                if num>=300 or (num and time.monotonic()>deadline):
                    page['more']=True;break
                page['cursor']=x['id'];page['checked']+=1
            path=e.fullpath(db,j,x)
            k=kind(path) or ('hold' if e.ops.allowed(path) else '')
            if k in ('hold','build','pyc'):continue
            baseline=json.loads(x['identity'])
            if page is not None and k=='backup':
                matched=next(pattern for group,pattern,_ in RULES if group=='backup').fullmatch(path)
                if matched:
                    page.setdefault('series',[]).append(dict(key=str(x['id']),path=path,mtime=x['mtime'],size=x['size'],series=os.path.join(os.path.dirname(path),matched[1]+'….'+matched[2])))
            r=dict(key=str(x['id']),path=path,group=k,size=x['size'],estimate=x['size'],baseline=baseline,identity=baseline[0],dir=False,action='Delete',label=LABELS.get(k,'Other'))
            if k in LOGS or k=='backup':r['policy']=policy or dict(days=90,keep=3,backupDays=30,journalDays=30)
            try:
                require(not issue,issue)
                require(k and x['size'],'No blocks to free or unknown rule.')
                if k in ('apt','temp','aptcache'):
                    if k=='apt' and pkgs is None:pkgs=installed()
                    with apt_lock(e):check_file(e,r,opts,opened,pkgs,state=state)
                else:check_file(e,r,opts,opened,pkgs,state=state)
            except (OSError,ValueError) as err:
                if isinstance(err,FileNotFoundError):
                    why='Removed or moved by DiskPeek.' if path in removed else 'File or directory disappeared outside this plan.'
                elif isinstance(err,PermissionError):why='Read permission denied.'
                elif isinstance(err,ValueError):why=str(err)
                else:why='System error · '+str(err.errno)
                label=r['label']+' · '+why
                reasons[label]=reasons.get(label,0)+1
                if page is not None:page['excluded'].append(dict(key=r['key'],path=path,group=k,size=x['size'],why=why,status=disposition(why)))
                skipped+=1;continue
            rows.append(r)
    return rows,skipped,notes
def images(e,j,opts,stats=None,inventory=None):
    if j['root']!='/':return [],0,['Docker requires scanning /.']
    svc=e.ops.module('services')
    data=svc.docker() if inventory is None else inventory
    if stats is not None:e.ops.module('identity').decorate(e,data)
    if data.get('unavailable'):
        if stats is not None:stats['dockerError']=data['unavailable']
        return [],0,[data['unavailable']]
    if stats is not None:
        stats.update(dockerUTC=int(time.time()),inventory=[dict(key=x['fullId'],path=x['name'],hint=x.get('hint'),created=x.get('created'),size=x['size'],unique=x.get('unique'),refs=x.get('refs'),digest=x.get('digest') or [],links=[dict(name=c.get('name'),status=c.get('status')) for c in data.get('Containers',data.get('containers',[])) if c.get('imageKey')==x['fullId']]) for x in data.get('images',[])],images=len(data.get('images',[])),unused=sum(x['refs']==0 for x in data.get('images',[])),stopped=sum(x['status'] in ('exited','dead','created') for x in data.get('containers',[])),buildCount=len(data.get('cache',[])),buildBytes=sum((x.get('size') or 0) for x in data.get('cache',[]) if x.get('status')=='Cache'))
    rows=[];skipped=0
    for x in data.get('images',[]):
        if x['refs']!=0:
            if stats is not None:stats.setdefault('blockedImages',[]).append(dict(key=x['fullId'],path=x['name'],why='Linked container.' if x.get('refs') else 'Reference count unknown.',size=x['size']))
            continue
        r=dict(group='docker',image=True,key=x['fullId'],path=x['name'],digest=x.get('digest'),unique=x['unique'],size=x['size'],estimate=x['unique'] or 0,action='Remove image',label=LABELS['docker'])
        r['manual']=not x.get('digest') or x['name'] in ('Untagged','<none>:<none>')
        r['origin']='Untagged' if x['name'] in ('Untagged','<none>:<none>') else 'Missing digest · possibly built locally' if r['manual'] else 'Repository digest'
        try:e.ops.eligible(r,x,opts,True)
        except ValueError as exc:
            skipped+=1
            if stats is not None:
                stats.setdefault('blockedImages',[]).append(dict(key=x['fullId'],path=x['name'],why=str(exc),size=x['size']))
                why='Docker · '+str(exc);stats.setdefault('reasons',{}).setdefault(why,0);stats['reasons'][why]+=1
            continue
        rows.append(r)
    if rows and not svc.same_disk(j['disk']['device']):
        for r in rows:r.update(estimate=0,otherDisk=True)
        return rows,skipped,['Docker disk unverified. Images excluded from target.']
    return rows,skipped,[]
def measures(j,rows):
    # Container layers are external to the file rules and never added to file bytes.
    detected=j['bytes']
    eligible=sum(x['estimate'] for x in rows if not x.get('image') and not x.get('service'))
    return dict(detected=detected,eligibleFiles=eligible,protectedFiles=max(0,detected-eligible),dockerEstimate=sum(x['estimate'] for x in rows if x.get('image')))
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def handle(e,j,a,inventory=None):
    ops=e.ops;opts=ops.cfg(e);op=a('operation')
    require(j and j['id']==(e.usable(e.jobs()) or {}).get('id') and j['state']=='done' and j['mode']=='full' and (j.get('survey') or {}).get('revision')==14,'Latest successful full scan required.')
    require(not e.emergency() and not ops.busy(e),'Operation in progress or less than 128 MiB available for indexes.')
    require(not any(x['state'] in e.ACTIVE for x in e.jobs()),'Scan in progress.')
    require(j.get('exclusions',[])==opts['exclude'],'Exclusions changed. Run a full scan again.')
    cap=capacity(e,j)
    policy=retention(a)
    if op in ('wiz_files','wiz_images'):
        reasons={};stats={}
        page=dict(cursor=max(0,int(a('cursor','0'))),checked=0,more=False,excluded=[])
        restore=json.loads(a('restoreIds','null'))
        if restore is not None:
            require(isinstance(restore,list) and 1<=len(restore)<=500 and all(type(i)==int and 0<i<2**62 for i in restore),'Invalid draft.')
        rows,skipped,notes=files(e,j,opts,reasons,policy,page if a('paged')=='1' and restore is None else None,ids=restore) if op=='wiz_files' else images(e,j,opts,stats)
        
        if op=='wiz_files' and a('extended')=='YES' and not page['more']:
            if j['root']=='/':notes.append(e.areas.packages(True))
            more,info=ops.module('maintenance').inspect(e,j,opts,policy['journalDays'])
            rows+=more;notes+=info
        if op=='wiz_files' and not page['more']:
            stats['growth']=e.health.growth(e,j)
            stats['customCount']=j['survey'].get('customCount',0)
        reasons.update(stats.pop('reasons',{}))
        for r in rows:r['token']=digest(r)
        if op=='wiz_files' and j['survey'].get('areaIndex') and a('paged')=='1':
            batch=[r for r in rows+page['excluded'] if not r.get('service')]
            ids=[int(r['key']) for r in batch]
            if ids:
                with e.c.database(e.p(j['id']+'.db')) as db:
                    sql='select id,area from fileareas where id in ('+','.join('?' for _ in ids)+')'
                    byid=dict(db.execute(sql,ids))
                for r in batch:r['area']=byid.get(int(r['key']))
        return dict(page=page,rows=rows,skipped=skipped,notes=notes,cap=cap,reasons=reasons,stats=stats,summary=measures(j,rows))
    path=e.p('wizard.json')
    if op=='wiz_check':
        keys=json.loads(a('keys','[]'))
        require(isinstance(keys,list) and 1<=len(keys)<=500 and all(type(k)==str for k in keys) and len(set(keys))==len(keys),'Select 1 to 500 items.')
        advanced=a('mode')=='advanced'
        ids=json.loads(a('fileIds','null'))
        if ids is not None:require(isinstance(ids,list) and len(ids)<=500 and all(type(i)==int and 0<i<2**62 for i in ids),'Invalid file selection.')
        rows=files(e,j,opts,policy=policy,ids=ids)[0]
        if advanced:rows+=ops.module('maintenance').inspect(e,j,opts,policy['journalDays'])[0]
        if advanced and a('images')=='YES':rows+=images(e,j,opts,inventory=inventory)[0]
        steps=[r for r in rows if (advanced or r['group'] in SAFE) and digest(r) in keys]
        matched={digest(r) for r in steps}
        missing=[str(i+1) for i,key in enumerate(keys) if key not in matched]
        require(not missing,'Changed plan items no. '+', '.join(missing[:10])+'. Analyze again and check selection.')
        advanced=any(r['group'] not in SAFE for r in steps)
        steps.sort(key=lambda r:ORDER.index(r['group']))
        doc=dict(schema=22,id=uuid.uuid4().hex,job=j['id'],advanced=advanced,steps=steps,until=time.time()+900,options=digest(opts),policy=policy)
        ops.durable(e,path,doc)
        return dict(approval=doc['id'],ttl=900,cap=cap)
    require(op=='wiz_run','Unknown action.')
    d=e.c.read(path)
    require(d and d.get('schema')==22 and d['id']==a('approval') and d['job']==j['id'] and d['until']>time.time() and d['options']==digest(opts),'Plan expired. Check again.')
    require(opts['enabled'] and a('confirm')=='EXECUTE' and a('consent')=='YES','Enable writes and confirm actions.')
    groups={r['group'] for r in d['steps']}
    require('docker' not in groups or a('rebuild')=='YES','Confirm image recovery.')
    manual=sorted(r['key'] for r in d['steps'] if r.get('manual'))
    require(not manual or (d['advanced'] and a('local')=='CONFIRMED' and json.loads(a('localIds','[]'))==manual),'Confirm you can rebuild each image without a tag or digest.')
    require('backup' not in groups or a('restore')=='YES','Confirm a newer backup was tested.')
    require(not groups.intersection(LOGS) or a('retention')=='YES','Confirm log retention.')
    require(not groups.intersection({'hold','rotate','build','pyc'}),'Retired action. Analyze again.')
    for r in d['steps']:r.update(status='Pending')
    key=uuid.uuid4().hex
    task=dict(id=key,approval=d['id'],job=j['id'],wizard=True,policy=d['policy'],advanced=d['advanced'],root=j['root'],disk=j['disk'],created=time.time(),state='queued',steps=d['steps'],until=d['until'],goal=max(0,min(int(a('goal','0')),10**16)))
    ops.durable(e,path,{})
    ops.durable(e,e.p('execution.json'),task)
    ops.launch(e,'execute',key)
    return dict(task=task)

def worker(e,task):
    ops=e.ops;dst=e.p('execution.json');steps=task['steps']
    task.update(state='running',started=time.time(),done=0)
    with open(e.p('execution.progress'),'wb'):pass
    ops.durable(e,dst,task)
    def halted():return os.path.exists(e.p(task['id']+'.halt'))
    try:
        require(task['until']>time.time(),'Checks expired before execution started.')
        cap=capacity(e,task)
        task.update(before=cap['free'],total=cap['total'],current=cap['free'])
        ops.durable(e,dst,task)
        for index,r in enumerate(steps):
            if halted():break
            r.update(status='Checking',ts=time.time())
            opts=ops.cfg(e)
            require(opts['enabled'] and not e.emergency(),'Writes disabled or insufficient index space.')
            capacity(e,task)
            k=r['group']
            r.update(status='Running')
            ops.progress(e,task,index)
            require(k not in ('hold','rotate','build','pyc'),'Retired action.')
            if k=='journal':
                r['result']=ops.module('maintenance').perform(e,task,r,opts)
            elif k=='docker':
                if r['estimate']:require(ops.module('services').same_disk(task['disk']['device']),'Docker disk changed.')
                ops.image_check(r,opts,True)
                ops.module('services').remove_image(r['key'])
                r['result']='Image removed'
            else:
                with (apt_lock(e) if k in ('apt','temp','aptcache') else contextlib.nullcontext()):
                    check_file(e,r,opts,process_state(e),installed() if k=='apt' else None,True)
                r['result']='File deleted'
            task['done']+=1
            r.update(status='Done',ts=time.time())
            task.update(current=capacity(e,task)['free'])
            ops.progress(e,task,index)
        task['state']='stopped' if task['done']<len(steps) else 'done'
    except Exception as exc:
        task.update(state='review',note=str(exc) if isinstance(exc,ValueError) else 'Review required · '+type(exc).__name__)
        for row in steps:
            if row['status'] in ('Checking','Running'):row.update(status='Checking',result=task['note'])
    for r in steps:
        if r['status']=='Pending':r.update(status='Skipped')
    try:task.update(after=capacity(e,task)['free'])
    except (OSError,ValueError):task.update(note='Final measurement unavailable.')
    task.update(finished=time.time())
    ops.durable(e,dst,task)
    ops.audit(e,'Wizard · '+('advanced' if task['advanced'] else 'standard'),task['state'],[r['path'] for r in steps],[r.get('result',r['status']) for r in steps],task['job'])
