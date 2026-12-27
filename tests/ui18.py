exec(open('wizard_test.py').read().split('setup();j=scan()')[0])
exec('\n'.join(open('areas_test.py').read().splitlines()[1:3]))
setup()
add('var/lib/docker/overlay2/abc/diff/server.bin',b'0'*5000000)
add('www/server/data/demo.err',b'0'*3000000)
add('www/wwwlogs/hosting.log',b'0'*1400000)
add('www/wwwroot/demo.test/index.php')
p=file.with_name('services.py')
p.write_text(p.read_text()+"""
def docker():
 return dict(images=[dict(fullId='sha256:'+str(i)*64,refs=refs,name=name,digest=[],id=str(i)*12,size=mb*2**20,shared=64*2**20,unique=(mb-64)*2**20,status='In use' if refs else 'Unreferenced') for i,(name,refs,mb) in enumerate([('web-prod:current',1,620),('web-prod:previous',0,470),('Untagged',0,281),('redis:7',1,93)],1)],layers=1400*2**20,ts=1798374312,containers=[],cache=[],volumes=[],projects=[])
""")
p.write_text(p.read_text()+"\ndef remove_image(key):assert key=='sha256:'+'2'*64\n")
j=scan();add('tmp/apt.key.a02021');j=scan()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=__import__('os').getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1366,'height':768},color_scheme='dark');page.set_default_timeout(4500)
 def route(r):
  resp=r.fetch();data=resp.json()
  if 'bootstrap' in r.request.url:
   data['data']['host']='vps-demo'
   data['data']['os']='Ubuntu 24.04 LTS'
  r.fulfill(response=resp,body=json.dumps(data).replace(str(f)+'/', '/').replace(str(f),'/'))
 page.route('**/plugin?**',route)
 page.on('pageerror',lambda x:print('ERROR',x))
 def click(txt):page.get_by_text(txt,exact=True).first.click();page.wait_for_timeout(350)
 def shot(n):
  page.wait_for_timeout(350)
  page.screenshot(path='artifacts/v15-'+n+'.png')
 def log(n,loc='main'):print(n,page.locator(loc).first.inner_text()[:460].replace('\n',' | '))
 def top():page.locator('main').evaluate('e=>e.scrollTop=0')
 def home():page.goto('http://127.0.0.1:%s'%srv.server_port);page.wait_for_timeout(850)
 op('options',options=json.dumps(dict(enabled=True,root=str(f))),confirm='ENABLE')
 errors=[]
 page.on('console',lambda msg:errors.append(msg.text) if msg.type=='error' else None)
 home();log('home');shot('home18')
 def nav(k):page.locator('[data-nav="'+k+'"]').click();page.wait_for_timeout(450)
 nav('plan');log('plan');shot('clean18')
 click('Docker images');shot('dock18')
 page.locator('.image15 button').first.click();click('Close preview') if False else page.keyboard.press('Escape')
 page.get_by_text('Add standard items').first.click();click('Check plan');log('checked');shot('summary18')
 click('Back')
 nav('areas')
 for k in ['backup','logs','panel','system','web','data','duplicates','map']:
  page.locator('select[aria-label="Specialized view"]').select_option(k);page.wait_for_timeout(350);log(k)
  if k=='backup':
   shot('backup18');page.locator('.diag select').first.select_option(label='Protected')
   assert 'Review required' not in page.locator('.diag tbody').first.inner_text() and page.locator('.diag tbody tr').count()==3
 for k in ['Sites','Docker']:page.locator('.sub button').filter(has_text=k).first.click()
 for k in ['Directories','Files','History','Operations','Settings','Schedules','Local events']:click(k)
 print(errors);assert not errors
 b.close()
srv.shutdown();shutil.rmtree(tmp)
