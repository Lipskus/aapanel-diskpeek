"""One classification per scanned file. Sizes here are usage, never promises of savings."""
import os,re,time,heapq,subprocess
from collections import Counter
TITLES={
 'apt':('APT','Check installers and incomplete downloads. APT manages package lists.'),
 'system':('System and kernels','Keep active and fallback kernels. Use the system package manager.'),
 'journal':('systemd journals','Review journald retention. The service manages active files and archives.'),
 'tmp':('Temporary files','Check ownership and open files. Age alone is insufficient.'),
 'panel':('aaPanel','Check monitoring retention and log rotation. Do not delete system.db.'),
 'php':('PHP','Compare with active PHP-FPM versions. The src directory may contain a live installation.'),
 'web':('Nginx and web','Check cache expiration and rotation. Do not remove active installations.'),
 'docker':('Docker and containerd','Use the Docker view. Do not manually delete layers, active cache or volume data.'),
 'python':('Python and pip','Distinguish downloads from live environments. Keep locally built packages without backups.'),
 'node':('Node.js','Check npm, Yarn and pnpm per account. The pnpm store may be shared.'),
 'composer':('Composer','Verify access to private packages before removing archives.'),
 'wp':('WordPress','Clear cache through the plugin. Check update status before touching upgrade.'),
 'db':('Databases','Check retention, replication and backups. Data files, WAL and binlogs are protected.'),
 'backup':('Backups','Compare equal-size archives in Duplicates. Test restoring a newer copy.'),
 'crash':('Crash dumps','Complete diagnostics first. Dumps may contain sensitive data.'),
 'trash':('Trash','Verify original location and owner. Empty trash from the owning app.')}
CATEGORIES={'apt':'System','system':'System','journal':'Logs','tmp':'Temporary','panel':'aaPanel','php':'PHP','web':'Web server','docker':'Containers','python':'Python','node':'Node.js','composer':'Composer','wp':'Websites','db':'Databases','backup':'Backups','crash':'Crash dumps','trash':'Trash'}
def locate(path):
    x=path.lower();n=x.rsplit('/',1)[-1]
    if x.startswith('/var/cache/man/'):return 'system','Man page cache'
    if x.startswith(('/var/lib/docker/','/var/lib/containerd/','/www/server/docker/')):
        return 'docker','Container logs' if n.endswith('-json.log') else 'BuildKit' if '/buildkit/' in x else 'Volumes' if '/volumes/' in x else 'Layers and data'
    if '/.recycle_bin/' in x or '/recycle_bin/' in x or '/.local/share/trash/' in x or '/.trash-' in x or '/.trash/' in x:return 'trash','aaPanel trash' if 'recycle_bin/' in x else 'System trash'
    if x.startswith(('/var/crash/','/var/lib/systemd/coredump/')) or re.fullmatch(r'core\.\d+',n):return 'crash','Memory dumps' if 'coredump/' in x or n.startswith('core.') else 'Crash reports'
    if x.startswith(('/var/cache/apt/','/var/lib/apt/lists/','/var/log/apt/')):
        return 'apt','Partial downloads' if '/partial/' in x else 'DEB installers' if n.endswith('.deb') else 'APT lists and state'
    if x.startswith(('/boot/','/usr/lib/modules/','/lib/modules/','/usr/src/linux-headers-','/usr/src/linux-image-')):
        return 'system','Active kernel' if os.uname().release in path else 'Other boot files and modules'
    if x in ('/swapfile','/swap.img','/swap','/var/swapfile') or n.endswith('.swap'):return 'system','Possible swap · protected'
    if x.startswith(('/var/log/journal/','/run/log/journal/')):return 'journal','Archives' if '@' in n else 'Current and other'
    if x.startswith(('/www/backup/','/var/backups/')) or '/wp-content/updraft/' in x or '/wp-content/ai1wm-backups/' in x or (('/backup/' in x or '/backups/' in x) and n.endswith(('.zip','.gz','.sql','.tar','.bak','.7z'))):return 'backup','Databases' if 'database/' in x or '.sql' in n else 'Sites' if '/site/' in x else 'Archives'
    if '/wp-content/' in x:
        for folder,label in (('upgrade','Update leftovers'),('upgrade-temp-backup','Update backups'),('cache','Plugin cache'),('litespeed','LiteSpeed'),('w3tc-cache','W3 Total Cache'),('et-cache','Divi'),('wflogs','Wordfence')):
            if '/wp-content/'+folder+'/' in x:return 'wp',label
    if '/.cache/pip/' in x or '/.pip/cache/' in x or x.startswith('/var/cache/pip/'):return 'python','Wheel packages' if n.endswith('.whl') else 'pip cache'
    if '/__pycache__/' in x and n.endswith('.pyc'):return 'python','Bytecode'
    if '/.npm/' in x or '/.cache/npm/' in x:return 'node','npm logs' if '/_logs/' in x else 'npm cache'
    if '/.cache/yarn/' in x or '/.yarn/cache/' in x or '/share/.cache/yarn/' in x:return 'node','Yarn cache'
    if '/.pnpm-store/' in x or '/pnpm/store/' in x:return 'node','pnpm store'
    if '/.cache/composer/' in x or '/.composer/cache/' in x:return 'composer','ZIP packages' if n.endswith('.zip') else 'Repository cache'
    if re.match(r'/www/server/(?:source|src)/(php|nginx)-[0-9]',x):return ('php' if '/php-' in x else 'web'),'Sources and builds'
    if x.startswith(('/tmp/','/var/tmp/')) or n.endswith(('.crdownload','.part')):return 'tmp','Installation leftovers' if n.endswith(('.part','.crdownload','.deb','.tar.gz')) or 'pip-' in x else 'Temporary data'
    if x.startswith(('/www/server/data/','/var/lib/mysql/','/var/lib/postgresql/','/var/lib/redis/','/www/server/redis/','/var/log/mysql/','/var/log/mariadb/','/var/log/postgresql/','/www/server/mysql/')):
        return 'db','WAL and binlogs' if '/pg_wal/' in x or re.search(r'(?:binlog|mysql-bin)\.\d+$',n) else 'Database logs' if re.search(r'\.(?:log|err)(?:$|[.-])',n) or '/var/log/' in x else 'Installation and libraries' if x.startswith(('/www/server/mysql/','/www/server/redis/')) and '/data/' not in x else 'Database data'
    if x.startswith('/www/server/panel/'):
        return 'panel','Monitoring' if n in ('system.db','system.db-wal','system.db-shm') else 'Logs' if '/logs/' in x else 'Cache' if '/cache/' in x else 'Updates' if '/update/' in x or '/backup/' in x else 'Installation'
    if x.startswith(('/www/server/php/','/var/lib/php/','/usr/lib/php/','/etc/php/','/usr/local/php/')) or re.match(r'php[0-9.]*-fpm',n):
        return 'php','Version backups' if re.search(r'(?:\.bak|\.old|_bak|_backup)(?:/|$)',x) else 'Sources and builds' if '/src/' in x or n.endswith(('.o','.lo','.a')) else 'Sessions' if '/sessions/' in x else 'Installation'
    if x.startswith(('/www/server/nginx/','/var/cache/nginx/','/var/log/nginx/','/var/log/apache2/','/www/wwwlogs/','/etc/nginx/','/usr/local/nginx/')):
        return 'web','Nginx cache' if '/cache/' in x or '_cache/' in x else 'Sources and builds' if '/src/' in x or '/objs/' in x or n.endswith(('.o','.lo')) else 'Web logs' if '/log/' in x or '/wwwlogs/' in x or '/logs/' in x else 'Installation'
    if n.endswith(('.dpkg-old','.dpkg-dist','.dpkg-new','.ucf-old','.rpmnew','.rpmsave')):return 'system','Update leftovers'
    return None

class Survey:
    def __init__(self):
        self.parts={};self.top={};self.archives=Counter();self.now=time.time()
    def add(self,match,i,b,st):
        k,part=match
        bucket=self.parts.setdefault(k,{}).setdefault(part,[0,0,0])
        bucket[0]+=1;bucket[1]+=b
        if st.st_mtime<self.now-30*86400:bucket[2]+=b
        if k=='backup' and b and st.st_nlink==1 and (len(self.archives)<50000 or st.st_size in self.archives):self.archives[st.st_size]+=1
        if b:
            top=self.top.setdefault(k,[])
            if len(top)<5:heapq.heappush(top,(b,i))
            elif top[0][0]<b:heapq.heapreplace(top,(b,i))
    def finish(self):
        return dict(parts=self.parts,top=self.top,sameSize=sum(v for v in self.archives.values() if v>1))
def describe(j):
    info=j.get('survey') or {};result=[]
    for key,(title,note) in TITLES.items():
        parts=info.get('parts',{}).get(key,{})
        result.append(dict(id=key,name=title,note=note,count=sum(x[0] for x in parts.values()),size=sum(x[1] for x in parts.values()),old=sum(x[2] for x in parts.values()),parts=parts,top=sorted(info.get('top',{}).get(key,[]),reverse=True)))
    return result
def packages(details=False):
    # Fixed read-only simulation, never execute removals or user-provided arguments.
    if not os.path.isfile('/usr/bin/apt-get'):return 'APT simulation unavailable.'
    try:
        p=subprocess.run(['/usr/bin/apt-get','-s','-o','Debug::NoLocking=true','-o','Dir::Cache::pkgcache=','-o','Dir::Cache::srcpkgcache=','autoremove'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=5,cwd='/',env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C'})
        if p.returncode==0:
            rows=[s for s in p.stdout.splitlines() if s.startswith(b'Remv ')]
            names=[s.split()[1].decode('ascii','ignore') for s in rows if len(s.split())>1 and re.fullmatch(rb'[a-z0-9+.:_-]+',s.split()[1])]
            return ('APT simulation · review %d packages including %d kernel packages. No automatic removal.'%(len(rows),sum(x.startswith(b'Remv linux-') for x in rows)))+(' '+', '.join(names[:50]) if details and names else '')
    except (OSError,subprocess.TimeoutExpired):pass
    return 'No reliable APT simulation result.'

def local_details(e,j):
    groups=describe(j)
    with e.c.database(e.p(j['id']+'.db')) as db:
        for group in groups:
            group['top']=[[b,i,e.fullpath(db,j,db.execute('SELECT * FROM items WHERE id=?',(i,)).fetchone())] for b,i in group['top']]
    return groups
