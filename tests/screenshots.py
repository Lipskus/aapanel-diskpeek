"""Capture the packaged plugin in both host themes, without a live aaPanel session."""
from fixture_wizard import *
from fixture_areas import map_fixture_paths

output=testdir.parent/'docs/images'
output.mkdir(exist_ok=True,parents=True)
version=json.loads((base/'info.json').read_text())['versions']
major,minor,_=version.split('-')[0].split('.')
future=version.split('-')[0] if '-rc.' in version else f'{major}.{int(minor)+1}.0'
map_fixture_paths()
setup()
for path,mb in [('var/lib/docker/overlay2/abc/diff/server.bin',32),('www/server/data/demo.err',14),('www/wwwlogs/hosting.log',9),('www/wwwroot/demo.test/index.php',19),('usr/share/demo.bin',11)]:
 add(path,bytes(mb*1024**2))
services=file.with_name('services.py')
with services.open('a') as source:
 source.write("""
def docker():
 rows=[('demo/web:current',1,620),('demo/web:previous',0,470),('Untagged',0,281),('redis:7',1,93)]
 images=[dict(fullId='sha256:'+str(i)*64,refs=refs,name=name,digest=[],id=str(i)*12,size=mb*2**20,shared=64*2**20,unique=(mb-64)*2**20,status='In use' if refs else 'Unreferenced') for i,(name,refs,mb) in enumerate(rows,1)]
 return dict(images=images,layers=1400*2**20,ts=time.time(),containers=[],cache=[],volumes=[],projects=[])
def remove_image(key):
 raise AssertionError('No deletion in screenshot fixtures')
""")
scan()
op('options',options=json.dumps(dict(enabled=True,root=str(f))),confirm='ENABLE')
errors=[]
prompt=False
def route(request):
 if 's=updates' in request.request.url:
  request.fulfill(json=dict(ok=True,data=dict(current=version,mode='notify',enabled=False,available=prompt,latest=future if prompt else version,checked=int(time.time()))))
  return
 response=request.fetch()
 result=response.json()
 if result.get('code')=='busy':return request.fulfill(response=response)
 assert result['ok'],result
 if 's=bootstrap' in request.request.url:
  data=result['data']
  data.update(host='vps-demo',os='Ubuntu 24.04 LTS',language='en')
  job=data['job']
  disk=job['disk']
  data['measurements']=[dict(device=disk['device'],total=disk['total'],ts=job['created']-43200*(12-i),used=disk['used']-v*1024**2) for i,v in enumerate([256,222,265,215,203,160,144,167,122,80,74,32])]
 request.fulfill(response=response,body=json.dumps(result).replace(str(f)+'/', '/').replace(str(f),'/'))
def capture(name):
 page.mouse.move(0,0)
 page.locator('main').evaluate('e=>e.scrollTop=0')
 for theme in ('dark','light'):
  page.evaluate('t=>document.documentElement.className=t',theme)
  page.locator('.dp.dark' if theme=='dark' else '.dp:not(.dark)').wait_for()
  page.wait_for_timeout(350)
  assert version in page.locator('header').inner_text()
  assert str(tmp) not in page.locator('.dp').inner_text()
  page.locator('.dp').screenshot(path=output/f'{name}-{theme}.png',animations='disabled')
 print(name,flush=True)
def nav(section):
 page.locator('[data-nav="'+section+'"]').click()
def click(label):
 page.get_by_text(label,exact=True).first.click()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
 page=b.new_page(viewport=dict(width=1420,height=1000),locale='en-GB',timezone_id='UTC')
 page.set_default_timeout(8000)
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.route('**/plugin?**',route)
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 page.locator('.cards15 button').first.wait_for()
 capture('overview')
 nav('plan')
 page.get_by_text('Add standard items').first.click()
 capture('cleanup')
 click('Docker images')
 page.locator('.image15 button').nth(1).click()
 page.locator('.shade button').first.wait_for()
 capture('docker-image')
 page.keyboard.press('Escape')
 click('Check plan')
 page.locator('.stage10-3').wait_for()
 capture('review-plan')
 click('Back')
 nav('areas')
 page.locator('select[aria-label="Specialized view"]').select_option('map')
 capture('disk-map')
 nav('settings')
 click('Updates · About DiskPeek')
 page.locator('.modes21 .sel').wait_for()
 capture('about')
 prompt=True
 page.reload()
 page.locator('.update21').wait_for()
 capture('update-prompt')
 assert not errors,errors
 b.close()
srv.shutdown()
shutil.rmtree(tmp)
