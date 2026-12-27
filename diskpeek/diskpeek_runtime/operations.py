"""Private state, explicit approvals and one-shot operations for DiskPeek."""
import os,stat,time,re,json,uuid,ctypes,contextlib,shutil,hashlib,sys,subprocess,types,importlib.util,fcntl,datetime,csv,io
from pathlib import Path
DEFAULTS=dict(enabled=False,schedule=False,quick=False,full=True,at='02:00',weekly='03:30',day=6,root='/',warn=80,critical=90,inode=90,minimum=0,repeat=24,quietStart=0,quietEnd=0,days=30,auditDays=90,budget=250,exclude=[],protectedTags=[],minAge=7,limits={},notices=True)
CRON='/etc/cron.d/diskpeek_scans'
WORKER='/www/server/panel/plugin/diskpeek/diskpeek_runtime/engine.py'
TEMP=('/www/wwwroot/','/home/','/tmp/')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def cfg(e):
    return {**DEFAULTS,**(e.c.read(e.p('options.json')) or {})}
def module(name):
    sp=importlib.util.spec_from_file_location('dp_'+name,os.path.join(os.path.dirname(__file__),name+'.py'))
    m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
def private(e):
    q=e.p('quarantine')
    os.makedirs(q,mode=0o700,exist_ok=True)
    s=os.lstat(q)
    require(stat.S_ISDIR(s.st_mode) and not s.st_mode&0o077 and s.st_uid==os.geteuid(),'Invalid quarantine location.')
    return q
def inspect_record(e,rec):
    if rec['state'] not in ('pending','restoring','purging'):return rec
    def check(folder,name):
        try:
            with folder as fd:
                st=os.stat(name,dir_fd=fd,follow_symlinks=False)
                return 'matches' if stat.S_ISREG(st.st_mode) and stamp(st)[:4]==rec['identity'][:4] else 'different'
        except FileNotFoundError:return 'missing'
        except (ValueError,OSError):return 'unverified'
    if not re.fullmatch('[a-f0-9]{32}',rec['id']):return rec
    original=check(trusted(e,rec['path']),os.path.basename(rec['path']))
    @contextlib.contextmanager
    def store():
        fd=os.open(private(e),e.FLAGS)
        try:yield fd
        finally:os.close(fd)
    stored=check(store(),rec['id'])
    return dict(rec,inspection='Original: '+original+' · Quarantine: '+stored)

def qrows(e):
    return sorted([e.c.read(str(f)) for f in Path(private(e)).glob('*.json') if re.fullmatch('[a-f0-9]{32}',f.stem)],key=lambda x:-x['ts'])
def stamp(s):
    return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink]
def parentstamp(fd):
    s=os.fstat(fd);return [s.st_dev,s.st_ino,s.st_uid,s.st_gid,s.st_mode]
@contextlib.contextmanager
def trusted(e,path):
    require(path.startswith(TEMP) and path==os.path.normpath(path) and not any(ord(t)<32 for t in path),'Scope not allowed.')
    require(not any(t.startswith('.') for t in path.split('/')[1:]),'Hidden path protected.')
    d=os.open('/',e.FLAGS)
    try:
        for part in os.path.dirname(path).split('/'):
            if not part:continue
            nxt=os.open(part,e.FLAGS,dir_fd=d);os.close(d);d=nxt
            s=os.fstat(d)
            require(s.st_uid in (0,os.geteuid()) and not s.st_mode&0o022,'Directory writable by another account. Manual review required.')
        yield d
    finally:os.close(d)
def allowed(path):
    return path.startswith(TEMP) and path.lower().endswith(('.part','.crdownload')) and not re.search(r'/(?:backup[s]?|mysql|redis|docker|containerd|ssl|private|certs|config|keys|data|wp-admin|wp-includes)/|\.(?:conf|cfg|key|pem|db|sql|aof|rdb|env|ini|sqlite|gz|zip|tar|7z)\.',path,re.I)
def move(src,old,dst,new):
    rename=getattr(ctypes.CDLL(None,use_errno=True),'renameat2',None)
    require(rename is not None,'Safe move unavailable.')
    if rename(src,os.fsencode(old),dst,os.fsencode(new),1):
        err=ctypes.get_errno()
        raise ValueError('Move failed. Target exists or unavailable (errno %s).'%err)
    os.fsync(src);os.fsync(dst)
def durable(e,path,doc):
    e.c.write(path,doc)
    with open(path,'rb') as f:os.fsync(f.fileno())
    fd=os.open(os.path.dirname(path),e.FLAGS)
    try:os.fsync(fd)
    finally:os.close(fd)
def protect(e,path):
    state=e.c.read(e.p('cleanup.json')) or {}
    return any(path==x or path.startswith(x.rstrip('/')+'/') for x in state.get('protected',[]))
def source(e,row,opts):
    path=row['path']
    require(allowed(path) and not protect(e,path),'Protected path.')
    require(not any(path==x or path.startswith(x+'/') for x in opts['exclude']),'Excluded path.')
    require(row.get('action')=='Quarantine' and not row['dir'],'Action not permitted.')
    with trusted(e,path) as fd:
        s=os.stat(os.path.basename(path),dir_fd=fd,follow_symlinks=False)
        require(stat.S_ISREG(s.st_mode) and stamp(s)==row['identity'] and s.st_nlink==1 and not (s.st_mode&0o7111),'Changed file, extra link or executable.')
        require(s.st_mtime<time.time()-opts['minAge']*86400,'Too recent.')
        require(s.st_dev==os.stat(private(e)).st_dev,'Private quarantine unavailable on this disk.')
        require(row.get('baseline')==[stamp(s),parentstamp(fd)],'File or directory changed since scan. Rescan.')
        return parentstamp(fd)
def relocate(e,row,run,opts):
    path=row['path'];name=os.path.basename(path);q=private(e)
    require(row.get('parentIdentity')==source(e,row,opts),'Parent directory changed.')
    _,_,opened,complete=module('diagnostics').processes()
    require(complete and path not in opened,'Active file or incomplete process check.')
    key=uuid.uuid4().hex;meta=os.path.join(q,key+'.json')
    with trusted(e,path) as src:
        dst=os.open(q,e.FLAGS)
        try:
            require(parentstamp(src)==row['parentIdentity'],'Directory replaced.')
            s=os.stat(name,dir_fd=src,follow_symlinks=False)
            require(stamp(s)==row['identity'],'File changed before move.')
            rec=dict(id=key,run=run,path=path,parent=parentstamp(src),identity=stamp(s),size=s.st_blocks*512,uid=s.st_uid,gid=s.st_gid,mode=oct(stat.S_IMODE(s.st_mode)),mtime=s.st_mtime,ts=time.time(),state='pending')
            durable(e,meta,rec)
            move(src,name,dst,key)
            moved=os.stat(key,dir_fd=dst,follow_symlinks=False)
            require(stamp(moved)[:4]==stamp(s)[:4] and moved.st_nlink==1,'Quarantine manifest check required.')
            rec.update(state='stored',identity=stamp(moved));durable(e,meta,rec)
        finally:os.close(dst)
def recover(e,key,action):
    require(re.fullmatch('[0-9a-f]{32}',key),'Unknown item.')
    q=private(e);meta=os.path.join(q,key+'.json');rec=e.c.read(meta)
    require(rec and rec['state']=='stored' and rec['id']==key,'Manifest verification required.')
    fd=os.open(q,e.FLAGS)
    try:
        s=os.stat(key,dir_fd=fd,follow_symlinks=False)
        require(stat.S_ISREG(s.st_mode) and stamp(s)==rec['identity'] and s.st_nlink==1,'Quarantine data changed.')
        if action=='restore':
            with trusted(e,rec['path']) as dst:
                name=os.path.basename(rec['path'])
                require(parentstamp(dst)==rec['parent'],'Destination directory changed.')
                require(name not in os.listdir(dst),'Name in use. File not overwritten.')
                rec['state']='restoring';durable(e,meta,rec)
                move(fd,key,dst,name);rec['state']='restored'
        elif action=='purge':
            rec['state']='purging';durable(e,meta,rec)
            os.unlink(key,dir_fd=fd);os.fsync(fd);rec['state']='purged'
        else:raise ValueError('Unsupported operation.')
        rec['finished']=time.time();durable(e,meta,rec)
    finally:os.close(fd)
    return rec
def eligible(row,image,options,manual=False):
    require(image and image['refs']==0 and row['key']==image['fullId'] and image['name']==row['path'] and image['unique']==row['unique'],'Image ID, tag or references changed.')
    require(re.fullmatch('sha256:[a-f0-9]{64}',row['key']) and row.get('digest')==image.get('digest'),'Image identity not confirmed.')
    dig=image.get('digest') or []
    require(all(re.fullmatch(r'[^\s@]+@sha256:[a-f0-9]{64}',d) for d in dig),'Invalid repository ID.')
    require(dig or (manual and row.get('manual') is True),'Image without digest requires individual approval.')
    require(not set(dig).intersection(options['protectedTags']),'Protected repository ID.')
    require(not any(x in options['protectedTags'] for x in [row['key'],*row['path'].split(', ')]),'Tag or image protected.')
    require(', ' not in row['path'],'Image has multiple tags. No automatic changes.')
def image_check(row,opts,manual=False):
    services=module('services')
    image=next((x for x in services.docker().get('images',[]) if x['fullId']==row['key']),None)
    eligible(row,image,opts,manual)
def audit(e,title,detail,paths,results,job='',run=''):
    with e.c.lock(e.p('review.lock')):
        state=e.c.read(e.p('cleanup.json')) or dict(protected=[],later={},audit=[])
        if run and any(x.get('run')==run for x in state['audit']):return
        state['audit'].insert(0,dict(run=run,ts=time.time(),action=title,status=detail,actor='UID 1',job=job,paths=paths,results=results))
        state['audit']=state['audit'][:250];durable(e,e.p('cleanup.json'),state)
def taskstate(e):
    t=e.c.read(e.p('execution.json'))
    if t and t['state'] in ('queued','running') and time.time()-t['created']>20:
        try:
            with e.c.lock(e.p('execution.lock'),False):
                t=e.c.read(e.p('execution.json'))
                if t['state'] in ('queued','running'):
                    t.update(state='interrupted',note='Check last action. No retry performed.')
                    durable(e,e.p('execution.json'),t)
        except BlockingIOError:pass
    if t and t.get('state')=='interrupted' and not t.get('archived'):
        rows=t.get('steps',[])
        audit(e,'Interrupted cleanup · '+t['id'], 'interrupted',
              [r.get('path','') for r in rows],
              [r.get('result') or ('Unknown outcome · verify manually' if r.get('status')=='Running' else r.get('status','Not started')) for r in rows],
              t.get('job',''),t['id'])
        t['archived']=True
        durable(e,e.p('execution.json'),t)
    return t
def busy(e):
    return (taskstate(e) or {}).get('state') in ('queued','running')
def worker(e,key):
    path=e.p('execution.json')
    with e.c.lock(e.p('execution.lock'),False):
        task=e.c.read(path)
        if not task or task['id']!=key or task['state']!='queued':return
        if task.get('wizard'):return e.wizard.worker(e,task)
        raise ValueError('Old plan unsupported. Analyze again.')
def launch(e,kind,key):
    exe=sys.executable if os.path.basename(sys.executable).startswith('python') else '/www/server/panel/pyenv/bin/python3'
    subprocess.Popen([exe,'-I','-B',os.path.join(e.HERE,'engine.py'),kind,key],cwd=e.DATA,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,close_fds=True)

def schedule_file(enabled):
    marker='# DiskPeek scan timer v1'
    if os.path.lexists(CRON):
        require(not os.path.islink(CRON) and Path(CRON).read_text().splitlines()[:1]==[marker],'Cron file conflict.')
        if not enabled:os.unlink(CRON);return
    if not enabled:return
    require(os.geteuid()==0 and os.path.realpath(os.path.join(os.path.dirname(__file__),'engine.py'))==WORKER and os.path.isdir('/etc/cron.d'),'Standard aaPanel installation and cron required.')
    for file in [Path(WORKER),*Path(WORKER).parents,*Path(WORKER).parent.glob('*.py')]:
        st=file.lstat()
        require(st.st_uid==0 and not st.st_mode&0o022 and not file.is_symlink(),'Untrusted permissions.')
    exe='/www/server/panel/pyenv/bin/python3' if os.access('/www/server/panel/pyenv/bin/python3',os.X_OK) else '/usr/bin/python3'
    require(os.access(exe,os.X_OK) and any(os.path.exists(x) for x in ('/usr/sbin/cron','/usr/sbin/crond')),'Cron not detected.')
    import tempfile
    fd,tmp=tempfile.mkstemp(dir='/etc/cron.d',prefix='.diskpeek-')
    try:
        with os.fdopen(fd,'w') as f:
            f.write(marker+'\n* * * * * root test -f '+WORKER+' && '+exe+' -I -B '+WORKER+' tick\n')
        os.chmod(tmp,0o644);os.replace(tmp,CRON)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def options(e,a):
    raw=json.loads(a('options','{}'));old=cfg(e);new=old.copy()
    require(isinstance(raw,dict),'Invalid settings.')
    for k in ('enabled','schedule','quick','full','notices'):
        if k in raw:
            require(type(raw[k])==bool,'Invalid switch.');new[k]=raw[k]
    if new['enabled'] and not old['enabled']:require(a('confirm')=='ENABLE','Confirm enabling writes.')
    for k,lo,hi in [('warn',1,99),('critical',2,100),('inode',1,100),('minimum',0,100000),('repeat',1,720),('day',0,6),('quietStart',0,23),('quietEnd',0,23),('days',1,30),('auditDays',1,365),('minAge',7,365),('budget',64,4096)]:
        label=dict(zip('warn critical inode minimum repeat day quietStart quietEnd days auditDays minAge budget'.split(),['Warning','Alarm','Inode','Free space','Repeat','Day','Quiet hours start','Quiet hours end','Alert history','Operation history','Incomplete download age','Budget']))[k]
        v=raw.get(k,new[k])
        require(re.fullmatch('[0-9]{1,8}',str(v)) and lo<=int(v)<=hi,label+' · enter an integer from %d to %d.'%(lo,hi))
        new[k]=int(v)
    require(new['warn']<new['critical'],'Warning threshold must be lower than alarm.')
    for k in ('at','weekly'):
        v=raw.get(k,new[k]);require(re.fullmatch('(?:[01][0-9]|2[0-3]):[0-5][0-9]',v),'Invalid time.');new[k]=v
    new['root']=raw.get('root',new['root'])
    if new['schedule'] or 'root' in raw:require(new['root'] in [x['path'] for x in e.roots()],'Unsupported scheduled directory.')
    for k in ('exclude','protectedTags'):
        values=raw.get(k,new[k])
        require(isinstance(values,list) and len(values)<=100 and all(isinstance(s,str) and 0<len(s)<512 for s in values),'Check rules.')
        if k=='exclude':require(all(x.startswith('/') and x!='/' and x==os.path.normpath(x) for x in values),'Use absolute paths without trailing slash.')
        new[k]=list(dict.fromkeys(values))
    limits=raw.get('limits',old['limits'])
    require(isinstance(limits,dict) and len(limits)<=100,'Invalid thresholds.')
    require(all(k.isdigit() and re.fullmatch('[0-9]{1,6}',str(v)) and int(v)<=100000 for k,v in limits.items()),'Disk threshold · enter an integer from 0 to 100000 GiB.')
    new['limits']={k:int(v) for k,v in limits.items()}
    if new['schedule']:
        require(new['quick'] or new['full'],'Choose at least one scan type.')
        require(not(new['quick'] and new['full'] and new['at']==new['weekly']),'Use different scan times.')
    if new['schedule'] or old['schedule']:schedule_file(new['schedule'])
    with e.c.lock(e.p('review.lock')):
        st=e.c.read(e.p('cleanup.json'))
        if st:
            st.pop('plans',None)
            st['audit']=[x for x in st['audit'] if x['ts']>=time.time()-new['auditDays']*86400]
            e.c.write(e.p('cleanup.json'),st)
    durable(e,e.p('options.json'),new)
def notify(e,opts):
    if not opts['notices']:return []
    now=time.time();hour=time.localtime().tm_hour
    start,end=opts['quietStart'],opts['quietEnd']
    quiet=start<=hour<end if start<=end else hour>=start or hour<end
    state=e.c.read(e.p('notifications.json')) or dict(last={},history=[])
    alerts={};seen=set()
    for r in e.roots():
        key=r['device']
        if key in seen or not r['total']:continue
        seen.add(key)
        used=round(r['used']*100/r['total'],1)
        level=2 if used>=opts['critical'] or (r['inode'] or 0)>=opts['inode'] or r['free']<opts['limits'].get(key,opts['minimum'])*1024**3 else (1 if used>=opts['warn'] else 0)
        if level:alerts[key]=dict(level=level,text='Disk '+r['path']+' · usage '+str(used)+'% · inode '+str(r['inode'])+'% · free '+str(round(r['free']/1024**3,2))+' GiB')
    old=sum(1 for x in qrows(e) if x['state']=='stored' and now-x['ts']>=7*86400)
    if old:alerts['quarantine']=dict(level=1,text='Quarantine · '+str(old)+' items waiting at least 7 days.')
    for k in list(state['last']):
        if k not in alerts:del state['last'][k]
    for k,r in alerts.items():
        prev=state['last'].get(k)
        if not quiet and (not prev or prev['level']!=r['level'] or now-prev['ts']>=opts['repeat']*3600):
            state['last'][k]=dict(ts=now,**r);state['history'].insert(0,state['last'][k])
    state['history']=[x for x in state['history'] if x['ts']>=now-opts['days']*86400][:100]
    if state!=e.c.read(e.p('notifications.json')):e.c.write(e.p('notifications.json'),state)
    return [] if quiet else list(alerts.values())
def tick(e):
    if not os.path.isdir(e.DATA):return
    s=os.lstat(e.DATA)
    require(s.st_uid==os.geteuid() and stat.S_ISDIR(s.st_mode) and not s.st_mode&0o077,'Invalid data directory.')
    with e.c.lock(e.p('tick.lock')):
        opts=cfg(e)
        if not opts['schedule']:return
        now=datetime.datetime.now();slot=now.strftime('%Y-%m-%d %H:%M')
        state=e.c.read(e.p('tick.json')) or {}
        state['heartbeat']=time.time()
        if now.minute%5==0:
            with e.c.lock(e.p("api.lock")):notify(e,opts)
        mode='full' if opts['full'] and now.weekday()==opts['day'] and slot.endswith(opts['weekly']) else 'quick' if opts['quick'] and slot.endswith(opts['at']) else ''
        if mode and state.get('slot')!=slot:
            state.update(slot=slot,status='Requested');e.c.write(e.p('tick.json'),state)
            try:
                j=e.handle('start_scan',types.SimpleNamespace(root=opts['root'],mode=mode))
                state['status']='Started' if j['created']>=now.timestamp() else 'Skipped · active scan'
            except Exception:state['status']='Skipped · check scope and tasks'
        e.c.write(e.p('tick.json'),state)

def duplicates(e,j,a):
    rid=int(a('scope','1'));minimum=max(1,int(a('minbytes','1048576')))
    require(j['state']=='done' and j['mode']=='full','Duplicates require a full scan.')
    with e.c.database(e.p(j['id']+'.db')) as db:
        r=db.execute('select * from items where id=? and dir=1',(rid,)).fetchone()
        require(r is not None,'Select a directory.')
        root=e.fullpath(db,j,r)
        require(root.startswith(('/www/wwwroot/','/home/','/www/backup/')) and root not in ('/www/wwwroot/','/home/','/www/backup/'),'Choose a specific site, account or backup subdirectory.')
        sql="""WITH RECURSIVE tree(id) AS (SELECT ? UNION ALL SELECT i.id FROM items i JOIN tree t ON i.parent=t.id where i.dir=1) SELECT i.* FROM items i JOIN tree t ON i.parent=t.id WHERE i.dir=0 and i.size>0 and i.logical>=? LIMIT 20001"""
        groups={}
        rows=db.execute(sql,(rid,minimum)).fetchall()
        require(len(rows)<=20000,'Over 20,000 files. Reduce scope or increase minimum size.')
        for r in rows:
            path=e.fullpath(db,j,r)
            if any(x.startswith('.') for x in path.split('/')) or not re.search(r'\.(?:png|jpe?g|gif|webp|svg|mp4|mov|mp3|wav|pdf|zip|gz|tar|7z|woff2?|ttf|css|js)$',path,re.I):continue
            if re.search(r'/(?:docker|containerd|mysql|redis|private|keys|certs|config|ssl|postgresql|secrets)/',path,re.I):continue
            groups.setdefault(r['logical'],[]).append(dict(id=r['id'],path=path,mtime=r['mtime']))
    candidates=[dict(size=s,files=v) for s,v in sorted(groups.items(),reverse=True) if len(v)>1][:100]
    if a('operation')=='candidates':return dict(groups=candidates,root=root)
    require(a('confirm')=='COMPARE','Content read consent required.')
    group=next((x for x in candidates if str(x['size'])==a('size')),None)
    require(group and len(group['files'])*group['size']<=512*1024**2,'Group exceeds 512 MiB or no longer exists.')
    hits={};deadline=time.monotonic()+15
    exclusions=cfg(e)['exclude']
    for f in group['files']:
        require(not any(f['path']==x or f['path'].startswith(x+'/') for x in exclusions),'Excluded file.')
        require(not protect(e,f['path']),'Protected file. Narrow scope.')
        parent=e.open_dir(os.path.dirname(f['path']))
        try:fd=os.open(os.path.basename(f['path']),os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW,dir_fd=parent)
        finally:os.close(parent)
        with os.fdopen(fd,'rb') as stream:
            s=os.fstat(fd)
            require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size==group['size'] and int(s.st_mtime)==f['mtime'] and str(s.st_dev)==j['disk']['device'],'File changed or linked. Rescan.')
            digest=hashlib.sha256()
            for chunk in iter(lambda:stream.read(1024**2),b''):
                require(time.monotonic()<deadline,'Comparison timed out.');digest.update(chunk)
            require(stamp(s)==stamp(os.fstat(fd)),'File changed during read.')
            hits.setdefault(digest.hexdigest(),[]).append(f)
    return dict(identical=[v for v in hits.values() if len(v)>1])

def handle(e,a,j):
    op=a('operation','status')
    if op in ('candidates','verify'):
        require(j is not None,'No scan.');return duplicates(e,j,a)
    if op=='stop':
        task=taskstate(e)
        require(task and task['id']==a('key'),'No task.');e.c.write(e.p(task['id']+'.halt'),True)
    elif op!='status':
        require(not busy(e),'Another task is running.')
        if op=='options':
            options(e,a)
            audit(e,'Settings','Writes enabled' if cfg(e)['enabled'] else 'Writes disabled',[],[])
        else:
            require(not any(x['state'] in e.ACTIVE for x in e.jobs()),'Finish scan first.')
            if op in ('restore','purge'):
                require(cfg(e)['enabled'] and a('confirm')==('RESTORE' if op=='restore' else 'DELETE'),'Confirmation missing or writes disabled.')
                rec=recover(e,a('key'),op)
                audit(e,'Restore' if op=='restore' else 'Permanent deletion','Completed',[rec['path']],[rec['state']])
            else:raise ValueError('Unknown operation.')
    opts=cfg(e);q=qrows(e)
    usage=indices=0
    for f in Path(e.DATA).iterdir():
        try:
            if f.is_file():
                n=f.stat().st_size;usage+=n
                if f.suffix in ('.db','.inventory','.db-journal'):indices+=n
        except FileNotFoundError:pass
    upcoming=[]
    if opts['schedule']:
        now=datetime.datetime.now()
        for delta in range(8):
            day=now+datetime.timedelta(days=delta)
            for name,enabled,slot in [('Full',opts['full'] and day.weekday()==opts['day'],opts['weekly']),('Quick',opts['quick'],opts['at'])]:
                if not enabled:continue
                h,m=map(int,slot.split(':'))
                when=day.replace(hour=h,minute=m,second=0,microsecond=0)
                if when>now:upcoming.append((when,name))
    nextScan=None
    if upcoming:
        when,name=min(upcoming)
        nextScan=name+' · '+when.astimezone().strftime('%d.%m.%Y %H:%M %Z (%z)')
    return dict(nextScan=nextScan,indices=indices,options=opts,task=taskstate(e),quarantine=[inspect_record(e,r) for r in q if r['state'] not in ('restored','purged')],store=private(e),usage=usage,tick=e.c.read(e.p('tick.json')),alerts=notify(e,opts),events=(e.c.read(e.p('notifications.json')) or {}).get('history',[]))
