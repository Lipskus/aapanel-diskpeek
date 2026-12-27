from fixture_wizard import *
p=file.with_name('areas.py')
p.write_text(p.read_text().replace('    x=path.lower();',f'    if path.startswith({str(f)!r}+"/"):path=path[{len(str(f))}:]\n    x=path.lower();'))
import importlib.util
def local(name):
 spec=importlib.util.spec_from_file_location('fixture_'+name,file.with_name(name+'.py'))
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
add('var/cache/apt/archives/lock')
new=[add('var/cache/apt/pkgcache.bin'),add('root/.cache/pip/http-v2/a/b/c/d/e/'+'a'*56+'.body',b'PK\x03\x04'),add('root/.cache/composer/repo/https---repo.packagist.org/provider-foo$bar.json',b'{'),add('www/server/data/mysql.err.2.xz',b'\xfd7zXZ\x00'),add('www/server/php/83/src/foo.o',b'\x7fELF\x02\x01'+bytes(10)+b'\x01\x00'),add('opt/lib/__pycache__/example.'+sys.implementation.cache_tag+'.pyc',importlib.util.MAGIC_NUMBER+bytes(12))]
safe=[add('www/server/data/mysql.err'),add('www/server/mysql/lib/example.a'),add('opt/lib/example.py',days=10),add('var/cache/apt/srcpkgcache.bin',days=2),add('opt/lib/__pycache__/absent.'+sys.implementation.cache_tag+'.pyc',importlib.util.MAGIC_NUMBER+bytes(12)),add('www/backup/site/manual.zip',b'PK\x03\x04'),add('var/log/mysql/mysql-bin.00001'),add('www/server/php/82/src/bad.o')]
backups=[archive('www/backup/site/demo/demo-2026-01-%02d-12-00-00.tgz'%(i+1),100-i) for i in range(11)]
recent=add('www/wwwlogs/aaa.log.1.gz',b'\x1f\x8b\x08',15)
j=scan()
for n in (1,3,5,10):
 results=op('wiz_files',keep=str(n))
 assert len([r for r in results['rows'] if r['group']=='backup'])==11-n
assert len(op('wiz_files',days='14')['rows'])==len(op('wiz_files')['rows'])+1
blocked('wiz_files',keep='0');blocked('wiz_files',journalDays='-1')
r=op('wiz_files');groups={x['group'] for x in r['rows']};print(groups,r['reasons'])
assert groups=={'backup','aptcache','metadata','piphttp','dbarchive'}
assert r['summary']['eligibleFiles']+r['summary']['protectedFiles']==r['summary']['detected']
assert 'Database software' in api('job_status')['categories']
keys=json.dumps([x['token'] for x in r['rows']])
blocked('wiz_check',mode='safe',keys=keys);blocked('wiz_check',mode='advanced',keys=keys,keep='1')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=__import__('os').getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1400,'height':1000});page.set_default_timeout(9000)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 def click(t):page.get_by_text(t,exact=True).first.click()
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 click('Cleanup disabled');page.locator('.dialog input').fill('ENABLE');click('Enable writes')
 click('Cleanup enabled');page.locator('.dialog input').fill('DISABLE');click('Disable writes')
 page.locator('.write12').filter(has_text='Cleanup disabled').wait_for()
 page.get_by_role('button',name='Review cleanup options',exact=True).click()
 click('Retention and recovery target')
 page.get_by_label('Keep per series').select_option('5')
 page.get_by_text('Over 30 days · keep 5 per series',exact=False).wait_for()
 page.screenshot(path='artifacts/advanced12.png')
 page.get_by_label('Old backups',exact=True).check()
 page.get_by_text('6 / 6 · Over 30 days · keep 5 per series',exact=True).wait_for()
 assert not errors,errors
 b.close()
op('options',options=json.dumps(dict(enabled=True,root=str(f))),confirm='ENABLE')
a=op('wiz_check',mode='advanced',keys=keys)['approval']
blocked('wiz_run',approval=a,consent='YES',confirm='EXECUTE',restore='YES')
op('wiz_run',approval=a,consent='YES',confirm='EXECUTE',restore='YES',retention='YES')
t=wait();assert t['state']=='done',t.get('note')
assert all(x.exists() for x in safe+new[-2:]+backups[-3:]+[recent])
assert all(not x.exists() for x in new[:-2]+backups[:-3])
print('All file rules, retention, read-only toggle OK')
# Simulate system tools only, never touch host profiles or journal.
p=file.with_name('maintenance.py');p.write_text(p.read_text().replace('t.st_uid==0','t.st_uid==os.geteuid()').replace("os.stat('/').st_dev","os.stat(STORE).st_dev"))
m=local('maintenance');m.BASE=str(f/'profiles');m.STORE=str(f/'journal');m.ROTATE='fake-logrotate';m.JOURNAL='fake-journalctl'
mid='c'*32
import io,builtins
m.open=lambda p,*a:io.StringIO(mid) if p=='/etc/machine-id' else builtins.open(p,*a)
m.trusted=lambda p,directory=False:None if p in (m.ROTATE,m.JOURNAL) else os.lstat(p)
e=types.SimpleNamespace(c=types.SimpleNamespace(read=lambda p:{}),p=lambda s:s)
cfg={'exclude':[]}
prof=add('profiles/nginx',b'/var/log/nginx/*.log {\n}\n')
add('journal/'+mid+'/system@foo.journal')
task={'root':'/'};calls=[];m.command=calls.append
rows=m.inspect(e,task,cfg,30)[0];assert len(rows)==1
assert len(m.inspect(e,task,{'exclude':['/home/admin']},30)[0])==1
assert not m.inspect(e,task,{'exclude':['/var/log']},30)[0]
for row in rows:m.perform(e,task,row,cfg)
assert len(calls)==1 and calls[0][-1]=='--vacuum-time=30d'
prof.write_text('changed')
try:m.perform(e,task,{'group':'rotate','key':'nginx'},cfg);raise AssertionError()
except ValueError:pass
assert len(calls)==1
print('Service command simulation and changed profile rejection OK')
srv.shutdown();shutil.rmtree(tmp)
