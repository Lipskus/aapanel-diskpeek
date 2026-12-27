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
 return dict(images=images,layers=1350*2**20,ts=time.time(),containers=[dict(name='demo-web',imageKey=images[0]['fullId'],info=images[0]['name'],id='d4a3521140bf',status='running',project='—',size=0),dict(name='demo-redis',imageKey=images[-1]['fullId'],info=images[-1]['name'],id='ae52f7261cb9',status='running',project='—',size=0)],cache=[],volumes=[],projects=[])
def remove_image(key):
 raise AssertionError('No deletion in screenshot fixtures')
""")
scan()
op('options',options=json.dumps(dict(enabled=True,root=str(f))),confirm='ENABLE')
errors=[]
prompt=False
overview=True
def route(request):
 if 's=updates' in request.request.url:
  request.fulfill(json=dict(ok=True,data=dict(current=version,mode='notify',enabled=False,available=prompt,latest=future if prompt else version,checked=int(time.time()))))
  return
 if request.request.resource_type=='document':
  resp=request.fetch()
  return request.fulfill(response=resp,body=resp.text().replace('<body style="background:#edf1f5">','<body><div class="layui-layer"><div class="layui-layer-title">DiskPeek</div><button class="layui-layer-close"></button>')+'</div>')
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
 if overview:
  data=result['data']
  post=request.request.post_data or ''
  if 's=bootstrap' in request.request.url:
   gib=1024**3
   now=int(time.time())-33*60
   for j in [data['job'],*data['history']]:
    j.update(created=now,elapsed=26,bytes=int(18.96*gib),categories={k:int(v*gib) for k,v in zip(['System','Containers','Database software','Websites','Other','Databases','Logs','PHP','aaPanel'],[5.39,3.71,3.17,2.05,1.5,1.4,.85,.55,.34])})
    j['disk'].update(total=int(71.61*gib),used=int(19.22*gib),free=int(52.37*gib),reserve=16*1024**2,inode=4.72)
    for a in j['areas']:
     a.update(size=int(gib*dict(db=4.3,docker=3.71,system=2.36,panel=991/1024,php=477/1024).get(a['id'],.1)),count=10)
   data['measurements']=[dict(device=disk['device'],total=disk['total'],ts=now-86400*(6-i),used=int(v*gib)) for i,v in enumerate([20.86,20.86,20.86,20.86,19.22,19.22])]
  if 'operation=status' in post:
   data['task']=dict(id='demo',wizard=True,state='done',created=int(time.time())-10000,steps=[],before=0,after=int(1.68*1024**3))
  if 'wiz_files' in post or 'wiz_images' in post:data.update(rows=[],stats={})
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
 page=b.new_page(viewport=dict(width=1400,height=800),locale='en-GB',timezone_id='UTC')
 page.set_default_timeout(8000)
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.route('**/plugin?**',route)
 page.route('http://127.0.0.1:%s/'%srv.server_port,route)
 page.set_viewport_size(dict(width=1400,height=800))
 page.add_init_script("localStorage.setItem('diskpeek.ui.max','1')")
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 page.get_by_text('No cleanup candidates',exact=True).wait_for()
 page.locator('.lastRC').wait_for()
 capture('overview')
 overview=False

 page.set_viewport_size(dict(width=1400,height=800))
 page.reload()
 page.locator('.cards15 button').first.wait_for()
 nav('areas')
 page.locator('.sub button').filter(has_text='Docker').first.click()
 page.get_by_text('demo/web:current',exact=True).first.wait_for()
 capture('analyzer-docker')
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
