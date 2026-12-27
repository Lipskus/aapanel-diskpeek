"""Fixed local service endpoints. No commands or paths from request parameters."""
import os,stat,re,time,subprocess,hashlib
PROFILES={'bt':'aaPanel','bt_panel':'aaPanel','aapanel-nginx':'Nginx','bt-nginx':'Nginx','mysqld':'MySQL','mysql-server-logs':'MySQL','nginx':'Nginx','mysql-server':'MySQL','mysql':'MySQL','mariadb':'MariaDB','mariadb-server':'MariaDB','aapanel':'aaPanel','bt-panel':'aaPanel','btpanel':'aaPanel'}
ROTATE='/usr/sbin/logrotate'
JOURNAL='/usr/bin/journalctl'
BASE='/etc/logrotate.d'
STORE='/var/log/journal'
def require(ok,why):
    if not ok:raise ValueError(why)
def syslog_dir(s):
    import grp
    try:return s.st_uid==0 and stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==0o775 and grp.getgrgid(s.st_gid).gr_name=='syslog'
    except KeyError:return False
def trusted(path,directory=False):
    p=''
    for part in path.split('/')[1:]:
        p+='/'+part
        s=os.lstat(p)
        require(s.st_uid==0,'Non-root owner · level %d.'%p.count('/'))
        require(not s.st_mode&0o022 or (p=='/var/log' and syslog_dir(s)),'Group or world writable · level %d · mode %04o.'%(p.count('/'),stat.S_IMODE(s.st_mode)))
        require(stat.S_ISDIR(s.st_mode) if p!=path or directory else stat.S_ISREG(s.st_mode),'Unexpected type or symlink · level %d.'%p.count('/'))
    return s
def command(args):
    p=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=45,cwd='/',env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C'})
    require(not p.returncode,'System tool failed. Check service before retrying.')
def digest(path):
    s=trusted(path)
    require(s.st_size<=131072 and s.st_nlink==1,'Nonstandard profile.')
    with open(path,'rb') as f:raw=f.read(131073)
    require(not re.search(rb'(?m)^\s*include\b',raw),'Profile includes other rules.')
    return hashlib.sha256(raw).hexdigest()
def policy(e,opts):
    state=e.c.read(e.p('cleanup.json')) or {}
    return opts.get('exclude',[])+state.get('protected',[])+[k for k,t in state.get('later',{}).items() if t>time.time()]
def inspect(e,j,opts,days):
    rows=[];notes=[]
    if j['root']!='/':return [],['Service actions require a scan of /.']
    blocked=policy(e,opts)+j.get('exclusions',[])
    def overlap(root):
        return any(os.path.commonpath([root,x]) in (root,x) for x in blocked)
    try:
        stage='ochrona'
        require(not overlap(STORE) and not overlap('/var/log/journal'),'Journal data protected or deferred.')
        stage='journalctl tool';trusted(JOURNAL)
        stage='machine ID'
        with open('/etc/machine-id') as f:mid=f.read(64).strip()
        require(re.fullmatch('[a-f0-9]{32}',mid),'Missing machine ID.')
        path=STORE+'/'+mid
        stage='Machine journal directory';s=trusted(path,True)
        require(s.st_dev==os.stat('/').st_dev and not os.path.ismount(path),'Separate journal disk.')
        archives=[]
        with os.scandir(path) as items:
            for x in items:
                if x.name.endswith(('.journal','.journal~')):
                    t=x.stat(follow_symlinks=False)
                    require(stat.S_ISREG(t.st_mode) and t.st_nlink==1 and t.st_uid==0,'Nonstandard journal files.')
                    if '@' in x.name or x.name.endswith('.journal~'):archives.append((x.name,t.st_ino,t.st_mtime_ns,t.st_blocks))
        if any(m/1e9<time.time()-days*86400 for _,_,m,_ in archives):
            rows.append(dict(group='journal',label='systemd journals',action='Retention',key='journal',path='Local journal · keep the last %d days'%days,days=days,signature=hashlib.sha256(repr(sorted(archives)).encode()).hexdigest(),size=sum(b*512 for _,_,_,b in archives),estimate=0,service=True))
        else:notes.append('Journal · no local archives older than %d days.'%days)
    except ValueError as exc:notes.append('Journal · '+stage+' · '+str(exc))
    except OSError as exc:notes.append('Journal · '+stage+' · '+('missing file or directory' if isinstance(exc,FileNotFoundError) else 'access error '+str(exc.errno)))
    found=set();present=set()
    for profile,title in PROFILES.items():
        path=BASE+'/'+profile
        if not os.path.lexists(path):continue
        present.add(title)
        try:
            require(not overlap(path),'Protected rotation profile.')
            trusted(ROTATE)
            sig=digest(path)
            with open(path,'rb') as src:profileText=src.read(131073)
            targets=[x.decode('ascii') for x in re.findall(rb'(?m)^\s*["\x27]?(/(?:www|var/log)/[a-zA-Z0-9_.*+/-]+)',profileText)][:12]
            if blocked:
                roots={'Nginx':['/var/log/nginx','/www/wwwlogs','/www/server/nginx/logs'],'MySQL':['/var/log/mysql','/var/log/mariadb','/var/lib/mysql','/www/server/data'],'aaPanel':['/www/server/panel/logs','/www/wwwlogs']}[title]
                for raw in re.findall(rb'(?m)(?:^|[ \t])["\x27]?(/[^ \t\n"\x27{}]+)',profileText):
                    target=os.fsdecode(raw)
                    fixed=re.split(r'[?*\[]',target)[0]
                    roots.append(os.path.dirname(fixed) if fixed!=target else fixed)
                require(not any(overlap(x) for x in roots),'Protected or deferred data in rotation scope.')
            summary=', '.join(targets) or 'Verify paths in profile'
            directives=[m.decode('ascii') for m in re.findall(rb'(?m)^\s*(rotate[ \t]+-?\d+|daily|weekly|monthly|copytruncate|compress|postrotate|prerotate|lastaction|firstaction|size[ \t]+[0-9kMG]+)\b',profileText)]
            rows.append(dict(preview=summary+' · '+', '.join(directives[:12]),group='rotate',label='Log rotation',action='Rotation',key=profile,path=title+' · '+path,signature=sig,size=0,estimate=0,service=True))
            found.add(title)
        except (ValueError,OSError) as exc:notes.append(title+' · '+profile+' · '+(str(exc) if isinstance(exc,ValueError) else 'tool or profile unavailable · code '+str(exc.errno)))
    missing=sorted(set(PROFILES.values())-present)
    if missing:notes.append('No supported logrotate profile detected · '+', '.join(missing)+'. Active files unchanged.')
    return rows,notes
def perform(e,task,r,opts):
    fresh=inspect(e,task,opts,r.get('days',30))[0]
    require(any(all(r.get(k)==v for k,v in x.items()) for x in fresh),'Journal, profile or protection changed. Analyze again.')
    if r['group']=='journal':
        with open('/etc/machine-id') as f:mid=f.read(64).strip()
        require(re.fullmatch('[a-f0-9]{32}',mid) and r['days'] in (7,14,30,60,90,180,365),'Invalid retention.')
        command([JOURNAL,'--directory='+STORE+'/'+mid,'--vacuum-time=%dd'%r['days']])
        return 'Journal retention applied'
    path=BASE+'/'+r['key']
    command([ROTATE,'--debug','--force',path])
    require(digest(path)==r['signature'],'Rotation profile changed.')
    command([ROTATE,'--force',path])
    return 'Rotation ran according to profile'
