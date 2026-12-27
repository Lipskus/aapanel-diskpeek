"""Account cache operations run unprivileged, relative to a validated directory."""
import os,stat,pwd,subprocess,sys,json
def owner(path):
    login=path.split('/')[2]
    try:u=pwd.getpwnam(login)
    except KeyError:raise ValueError('Unknown system account.')
    if u.pw_dir!='/home/'+login or not 1000<=u.pw_uid<65534 or u.pw_gid==0:raise ValueError('Nonstandard account or home directory.')
    return u
def unlink(fd,name,s,u):
    # No shell. Discard supplementary groups before accessing the file as its owner.
    code="""import os,sys,json,stat
fd,uid,gid=map(int,sys.argv[1:4])
os.setgroups([]);os.setgid(gid);os.setuid(uid)
name=sys.argv[4]
s=os.stat(name,dir_fd=fd,follow_symlinks=False)
if not (uid==os.getuid()==s.st_uid and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and [s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns]==json.loads(sys.argv[5])):sys.exit(1)
os.unlink(name,dir_fd=fd)"""
    p=subprocess.run([sys.executable,'-I','-B','-S','-c',code,str(fd),str(u.pw_uid),str(u.pw_gid),name,json.dumps([s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns])],pass_fds=(fd,),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd='/',env={},timeout=5)
    if p.returncode:raise ValueError('Deletion denied under account privileges.')
