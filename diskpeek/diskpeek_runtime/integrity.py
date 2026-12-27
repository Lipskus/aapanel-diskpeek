"""Read-only archive validation. Never extract paths or run archive members."""
import os,stat,time,zipfile,tarfile,gzip,contextlib

def check(stream,zipped,deadline):
    budget=8*1024**3
    def read(f):
        nonlocal budget
        while True:
            if time.monotonic()>deadline or budget<0:raise ValueError()
            chunk=f.read(1024**2)
            if not chunk:break
            budget-=len(chunk)
    files=0
    if zipped:
        with zipfile.ZipFile(stream) as z:
            if len(z.infolist())>100000:raise ValueError()
            for item in z.infolist():
                if item.is_dir():continue
                with z.open(item) as part:read(part)
                files+=1
    else:
        with gzip.GzipFile(fileobj=stream) as gz:
            with tarfile.open(fileobj=gz,mode='r|') as t:
                for m in t:
                    if len(t.members)>100000 or time.monotonic()>deadline:raise ValueError()
                    if not m.isfile():continue
                    with t.extractfile(m) as part:read(part)
                    files+=1
            read(gz)
    if not files:raise ValueError()
def verify(fd,name,pattern,path,keep,ops):
    match=pattern.fullmatch(path);candidates=[];deadline=time.monotonic()+90
    def info(n):return os.stat(n,dir_fd=fd,follow_symlinks=False)
    base=info(name)
    for n in os.listdir(fd):
        m=pattern.fullmatch(os.path.join(os.path.dirname(path),n))
        if not m or m.groups()!=match.groups():continue
        s=info(n)
        if stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==base.st_uid and not s.st_mode&0o7133 and s.st_size>1024 and base.st_mtime<s.st_mtime<time.time()-86400:
            candidates.append((s.st_mtime,n,ops.stamp(s)))
    if len(candidates)<keep:raise ValueError('Required backups missing.')
    chosen=sorted(candidates,reverse=True)[:keep]
    try:
        for _,n,identity in chosen:
            with os.fdopen(os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd),'rb') as f:
                if ops.stamp(os.fstat(f.fileno()))!=identity:raise ValueError()
                check(f,n.endswith('.zip'),deadline)
        if any(ops.stamp(info(n))!=sig for _,n,sig in chosen):raise ValueError()
    except Exception:raise ValueError('Could not verify newer archives within limits. Backup retained.')
