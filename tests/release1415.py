from fixture_wizard import *
import concurrent.futures,sqlite3
svc=file.with_name('services.py')
svc.write_text(svc.read_text()+"""
def docker():
 return dict(images=[dict(fullId='sha256:'+str(i)*64,refs=(1 if i==3 else 0),name=tag,digest=[],size=2**20,unique=2**19) for i,tag in [(1,'local:only'),(2,'Untagged'),(3,'used:tag'),(4,'a:1, b:2'),(5,'guard:tag')]])
""")
for i in range(3584):
 p=f/('var/cache/man/cat1/test%d.1.gz'%i);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'\x1f\x8b\x08hello')
 if i%5==0:os.utime(p,(time.time()-50*86400,)*2)
j=scan()
op('options',options=json.dumps(dict(enabled=True,root=str(f),protectedTags=['guard:tag'])),confirm='ENABLE')
r=op('wiz_images');assert len(r['rows'])==2 and all(x['manual'] for x in r['rows']) and len(r['stats']['blockedImages'])==3
one=r['rows'][0]
def plan():return op('wiz_check',keys=json.dumps([one['token']]),fileIds='[]',mode='advanced',images='YES')['approval']
def race(_):
 return plugin.operations(types.SimpleNamespace(operation='wiz_check',job=j,keys=json.dumps([one['token']]),fileIds='[]',mode='advanced',images='YES'))
with concurrent.futures.ThreadPoolExecutor(2) as pool:results=list(pool.map(race,range(2)))
assert any(r['ok'] for r in results) and all(r['ok'] or r.get('code')=='busy' for r in results),results
a,b=plan(),plan()
args=dict(consent='YES',rebuild='YES',confirm='EXECUTE',local='CONFIRMED',localIds=json.dumps([one['key']]))
assert [plugin.operations(types.SimpleNamespace(operation='wiz_run',job=j,approval=k,**dict(args,local='')))['ok'] for k in [a,b]]==[False,False]
a=plan()
blocked('wiz_run',approval=a,**dict(args,localIds='[]'))
blocked('wiz_run',approval=a,**dict(args,rebuild=''))
sys.modules['flask'].session['uid']=2;blocked('wiz_run',approval=a,**args);sys.modules['flask'].session['uid']=1
sys.modules['flask'].request.headers={};blocked('wiz_run',approval=a,**args);sys.modules['flask'].request.headers={'X-DiskPeek':'1','X-DiskPeek-Version':json.loads((base/'info.json').read_text())['versions']}
svc.write_text(svc.read_text()+"\ndef docker():return dict(unavailable='offline')\n")
op('wiz_run',approval=a,**args)
assert wait()['state']=='review' and not (tmp/'state/fake-image-removed').exists()
print('Docker unavailable, UID, CSRF, local and tag gates OK')
svc.write_text(svc.read_text().split("def docker():return dict(unavailable='offline')")[0])
a=plan();op('wiz_run',approval=a,**args)
assert wait()['state']=='done' and (tmp/'state/fake-image-removed').exists()
blocked('wiz_run',approval=a,**args)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=__import__('os').getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1400,'height':980});page.set_default_timeout(12000)
 errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 def click(t):page.get_by_text(t,exact=True).first.click()
 page.get_by_role('button',name='Review cleanup options',exact=True).click()
 page.get_by_text('Add standard items').wait_for()
 click('Next files');page.get_by_text('File page 2',exact=False).wait_for()
 click('Previous files');page.get_by_text('File page 1',exact=False).wait_for()
 click('Export')
 with page.expect_download() as dl:click('Analysis · anonymous JSON')
 page.keyboard.press('Escape')
 data=json.loads(Path(dl.value.path()).read_text())
 assert data['checked']==data['candidates']==3584 and len(data['excluded'])==2867 and len(data['rows'])==719
 assert 'local:only' not in str(data) and str(f) not in str(data) and len([x for x in data['rows'] if x['selected']])==0
 page.screenshot(path='artifacts/page14.png')


 click('Docker images')
 page.locator('.image15 button').first.click();page.locator('.details15 .green').click();page.keyboard.press('Escape')
 page.locator('.details15').wait_for(state='detached')
 page.locator('.select18').filter(has_text='Selected 1 of').wait_for()
 with page.expect_response(lambda r:'operation=wiz_check' in (r.request.post_data or '')) as checked:
  click('Check plan')
 result=checked.value.json()
 assert result['ok'],result
 page.get_by_text('Recovery is not guaranteed.',exact=False).wait_for()
 assert not errors,errors
 b.close()
print('3584 candidates, masked export, UI manual Docker OK')
shutil.rmtree(f/'var/cache/man')
older=archive('www/backup/site/probe_20260101_120000.tar.gz',120)
new=add('www/backup/site/probe_20260201_120000.tar.gz',b'\x1f\x8b\x08',15)
j=scan();r=op('wiz_files',keep='1')['rows'][0]
a=op('wiz_check',mode='advanced',keep='1',keys=json.dumps([r['token']]))['approval']
op('wiz_run',approval=a,confirm='EXECUTE',restore='YES',consent='YES')
assert wait()['state']=='review' and older.exists()
print('Damaged replacement blocked')
state=tmp/'state'
from diskpeek_runtime import common
# Wait for the worker's final history sync before injecting a crash fixture.
for attempt in range(100):
 try:
  with common.lock(str(state/'execution.lock')):break
 except BlockingIOError:time.sleep(.02)
else:raise AssertionError('Worker retained the execution lock')
x=json.loads((state/'execution.json').read_text());x.update(state='running',created=time.time()-60)
(state/'execution.json').write_text(json.dumps(x));assert op('status')['task']['state']=='interrupted'
(state/(j+'.db')).write_bytes(b'bad database')
assert any(x['bad'] for x in op('index_check')['rows'])
blocked('index_repair',confirm='')
op('index_repair',confirm='ISOLATE')
assert not (state/(j+'.db')).exists() and list(state.glob('isolated-*/*.db')) and older.exists()
print('Interrupted run, index isolation OK')
srv.shutdown();shutil.rmtree(tmp)
