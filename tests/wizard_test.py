exec(open('test.py').read().split('with sync_playwright()')[0])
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
 j=api('start_scan',root=str(f))
 for _ in range(100):
  time.sleep(.05)
  if api('job_status')['state']=='done':return j['id']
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
setup();j=scan()
keys=json.dumps([x['token'] for x in op('wiz_files')['rows']+op('wiz_images')['rows']])
rows=op('wiz_files')['rows']+op('wiz_images')['rows']
print([x['group'] for x in rows]);assert sorted(x['group'] for x in rows)==sorted(['apt','web','temp','logs','backup','docker'])
keys=json.dumps([x['token'] for x in rows])
blocked('wiz_check',keys=keys,mode='safe')
blocked('wiz_check',keys='["/etc/passwd"]',mode='advanced')
def check():return op('wiz_check',keys=keys,mode='advanced',images='YES')['approval']
a=check()
args=dict(approval=a,confirm='EXECUTE',consent='YES',rebuild='YES',restore='YES',retention='YES')
blocked('wiz_run',**args)
op('options',options=json.dumps(dict(enabled=True,root=str(f))),confirm='ENABLE')
blocked('wiz_run',**args)
args['approval']=check()
for k in ['confirm','consent','rebuild','restore','retention']:blocked('wiz_run',**{**args,k:''})
x=f/'var/cache/apt/archives/example_1.0_amd64.deb';x.rename(x.with_suffix('.orig'));shutil.copy2(x.with_suffix('.orig'),x)
op('wiz_run',**args);assert wait()['state']=='review';assert x.exists()
blocked('wiz_run',**args)
j=scan()
op('options',options=json.dumps(dict(enabled=False,root=str(f))))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=__import__('os').getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1300,'height':1000});page.set_default_timeout(6000)
 errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
 def click(t):page.get_by_text(t,exact=True).first.click()
 def shot(i):
  page.wait_for_timeout(220)
  page.screenshot(path='artifacts/wiz%d.png'%i)
  assert page.locator('main').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 click('Review cleanup options');page.get_by_text('Add standard items',exact=False).click();shot(2)
 assert page.locator('.pick10 input:checked').count()==3
 click('Check plan');page.locator('.aside10 input[type=text]').fill('ENABLE')
 click('Enable writes and check plan')
 page.locator('.aside10 input[type=checkbox]').check();shot(3)
 click('Clean selected categories');page.get_by_text('Cleanup complete',exact=True).wait_for();shot(5)
 assert not x.exists() and not (f/'tmp/apt.conf.abc123').exists() and (f/'tmp/user.tmp').exists()
 assert (f/'var/cache/nginx'/('b'*32)).exists() and not (f/'var/cache/nginx'/('a'*32)).exists()
 page.reload();click('View result');click('Back to selection');click('Retention and recovery target')
 page.locator('.goal10 input').fill('1');assert not page.get_by_text('Replace selection by target').count()
 assert not page.locator('[data-nav=plan]').inner_text().startswith('Cleanup · 1')
 for n in ('Archived logs','Old backups'):page.get_by_label(n,exact=True).check()
 shot(7)
 for width in [950,700,390]:
  page.set_viewport_size({'width':width,'height':880});shot(width)
 page.set_viewport_size({'width':1300,'height':1000})
 click('Check plan')
 page.locator('.aside10 input[type=text]').fill('EXECUTE')
 assert page.locator('.execute10').is_disabled()
 for box in page.locator('.aside10 input[type=checkbox]').all():box.check()
 shot(8)
 click('Delete selected data');page.get_by_text('Cleanup complete',exact=True).wait_for();shot(10)
 assert not errors,errors
 assert not op('status')['quarantine'] and not (tmp/'state/fake-image-removed').exists() and (f/'home/admin/test.part').exists()
 assert not (f/'var/log/nginx/access.log.2.gz').exists() and len(list((f/'www/backup/site').iterdir()))==3
 b.close()
print('Both wizard flows OK')
setup();j=scan()
keys=json.dumps([x['token'] for x in op('wiz_files')['rows']+op('wiz_images')['rows']])
p=file.with_name('wizard.py')
p.write_text(p.read_text().replace("            r.update(status='Checking'", "            time.sleep(.8)\n            r.update(status='Checking'"))
args['approval']=check()
run=op('wiz_run',**args)['task']
op('stop',key=run['id'])
t=wait()
assert t['state']=='stopped' and t['done']<=1 and any(x['status']=='Skipped' for x in t['steps']),t
print('Stop OK')
srv.shutdown();shutil.rmtree(tmp)
