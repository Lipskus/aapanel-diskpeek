from fixture_http import *
import struct
# Only fixture files are eligible. No requests are sent to a Docker daemon.
p=file.with_name('wizard.py')
s=p.read_text().replace("APT='/var/cache/apt/archives'","APT="+repr(str(f/'var/cache/apt/archives'))).replace("STATUS='/var/lib/dpkg/status'","STATUS="+repr(str(f/'status')))
s=s.replace("RULES=[(k,re.compile(expr)","RULES=[(k,re.compile(re.escape("+repr(str(f))+")+expr)").replace("if path.startswith(('/var/cache/'","if path.startswith(("+repr(str(f))+",'/var/cache/'").replace("not st.st_mode&0o022 or","part in ('workspace','tmp') or not st.st_mode&0o022 or").replace("if j['root']!='/':","if j['root']!="+repr(str(f))+":")
p.write_text(s)
p=file.with_name('operations.py')
p.write_text(p.read_text().replace("TEMP=('/www/wwwroot/','/home/','/tmp/')","TEMP=("+repr(str(f)+'/home/')+",)").replace("and not s.st_mode&0o022","and (part in ('workspace','tmp') or not s.st_mode&0o022)"))
p=file.with_name('diagnostics.py')
p.write_text(p.read_text()+"\ndef processes():return [],[],set(),True\n")
p=file.with_name('services.py')
p.write_text(p.read_text()+"""
def docker():
 return dict(images=[dict(fullId='sha256:'+'1'*64,refs=0,name='nginx:1.24',digest=['nginx@sha256:'+'2'*64],size=4*1024**3,unique=2*1024**3)])
def same_disk(device):return True
def remove_image(key):
 assert key=='sha256:'+'1'*64
 open('fake-image-removed','w').close()
""")
def add(path,header=b'',days=100):
 x=f/path;x.parent.mkdir(exist_ok=True,parents=True);x.write_bytes(header+b'x'*65536)
 os.utime(x,(time.time()-days*86400,)*2)
 return x
def archive(path,days):
 import tarfile,io
 x=add(path)
 with tarfile.open(x,'w:gz') as tar:
  part=tarfile.TarInfo('site.txt');part.size=4096;tar.addfile(part,io.BytesIO(os.urandom(4096)))
 os.utime(x,(time.time()-days*86400,)*2)
 return x
def setup():
 (f/'status').write_text('Package: example\nVersion: 1.0\nArchitecture: amd64\nStatus: install ok installed\n')
 add('var/cache/apt/archives/lock')
 add('var/cache/apt/archives/example_1.0_amd64.deb',b'!<arch>\ndebian-binary')
 add('var/cache/apt/archives/unknown_1.0_amd64.deb',b'!<arch>\ndebian-binary')
 add('var/cache/nginx/'+'a'*32,struct.pack('=4Q',5,int(time.time()-86400*90),0,0))
 add('var/cache/nginx/'+'b'*32,struct.pack('=4Q',5,int(time.time()+86400*90),0,0))
 add('tmp/apt.conf.abc123')
 add('tmp/apt.conf.young1',days=1)
 add('tmp/user.tmp')
 add('var/log/nginx/access.log.2.gz',b'\x1f\x8b\x08')
 add('home/admin/test.part')
 for i,days in enumerate([99,21,10,3]):
  archive('www/backup/site/site_example_20260%d01_003314.tar.gz'%(i+1),days)
def scan():
 global j
 j=api('start_scan',root=str(f))
 for _ in range(100):
  time.sleep(.05)
  if api('job_status')['state']=='done':
   j=j['id'];return j
 raise Exception(api('job_status'))
def op(operation,**kw):return api('operations',operation=operation,job=j,**kw)
def blocked(operation,**kw):
 r=plugin.operations(types.SimpleNamespace(operation=operation,job=j,**kw));assert not r['ok'],r
def wait():
 for i in range(100):
  r=op('status')['task']
  if r['state'] not in ('running','queued'):return r
  time.sleep(.06)
 raise Exception(r)
