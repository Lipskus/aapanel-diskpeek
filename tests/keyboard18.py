from fixture_wizard import *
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
 refused=[]
 def route(r):
  if 'operation=wiz_files' in (r.request.post_data or '') and not refused:
   refused.append(True)
   return r.fulfill(json={'ok':False,'code':'busy','error':'DiskPeek is busy.'})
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
 home();page.locator('[data-nav=plan]').click()
 page.get_by_text('Add standard items').wait_for()
 page.get_by_text('Add standard items').focus();page.keyboard.press('Enter')
 page.wait_for_timeout(180)
 assert '· 4' in page.locator('[data-nav=plan]').inner_text()
 page.reload();page.locator('[data-nav=plan]').filter(has_text='· 4').wait_for(timeout=8000)
 assert '· 4' in page.locator('[data-nav=plan]').inner_text()
 page.locator('[data-nav=areas]').click()
 page.locator('select[aria-label="Specialized view"]').select_option('backup')
 # Equal-sized archives have no guaranteed directory order. Exercise a
 # real selection change, then verify the exact file opened by Enter.
 for day in ('20260201','20260101'):
  name='site_example_'+day+'_003314.tar.gz'
  row=page.locator('.diag tbody tr').filter(has_text=name)
  row.press('Enter')
  page.locator('.diag .side h2').filter(has_text=name).wait_for()
  assert row.evaluate("node=>node.classList.contains('chosen')")
 page.get_by_text('Scan',exact=True).first.focus();page.keyboard.press('Enter')
 page.wait_for_timeout(100)
 assert page.locator('.dialog').first.evaluate('e=>e.getRootNode().activeElement===e')
 page.keyboard.press('Tab');page.keyboard.press('Shift+Tab')
 assert page.locator('.dialog').first.evaluate('e=>e.contains(e.getRootNode().activeElement)')
 page.keyboard.press('Escape')
 assert not page.locator('.dialog').count()
 assert not errors,errors
 assert refused
 print('Keyboard, busy read and draft OK')
 b.close()
srv.shutdown();shutil.rmtree(tmp)
