from fixture_wizard import *
setup()
version=json.loads((base/'info.json').read_text())['versions']
major,minor,_=version.split('-')[0].split('.')
future=version.split('-')[0] if '-rc.' in version else f'{major}.{int(minor)+1}.0' 
api('operations',operation='options',options=json.dumps(dict(root=str(f))))
assert not api('updates',actionName='status')['available']
assert not plugin.updates(types.SimpleNamespace(actionName='daily'))['ok']
sys.modules['flask'].request.headers.clear()
assert not plugin.updates(types.SimpleNamespace(actionName='enable'))['ok']
sys.modules['flask'].request.headers.update({'X-DiskPeek':'1','X-DiskPeek-Version':version})
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1366,'height':930})
 page.set_default_timeout(4000)
 errors=[]
 page.on('pageerror',lambda e: errors.append(str(e)))
 calls=[]
 def route(r):
  if 's=bootstrap' in r.request.url or 's=operations' in r.request.url:
   resp=r.fetch()
   r.fulfill(response=resp,body=resp.text().replace(str(f),'/'))
   return
  if 's=updates' not in r.request.url:return r.continue_()
  action=urllib.parse.parse_qs(r.request.post_data)['actionName'][0]
  calls.append(action)
  r.fulfill(json={'ok':True,'data':dict(current=version,retention=action=='keep_two',mode={'enable':'auto','disable':'manual'}.get(action,'notify'),enabled=action=='enable',available=action in ('startup','check'),latest=future if action in ('startup','check') else version,checked=1798374312)})
 page.route('**/plugin?**',route)
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 page.evaluate("document.documentElement.className='dark'")
 page.locator('.update21').wait_for()
 page.locator('.dp').screenshot(path='artifacts/prompt21.png')
 assert calls==['startup']
 page.once('dialog',lambda d:d.dismiss())
 page.locator('.update21 button.green').click()
 assert 'install' not in calls
 page.get_by_text('Remind me tomorrow').click()
 page.reload()
 page.locator('[data-nav=settings]').click()
 page.get_by_text('Updates · About DiskPeek',exact=True).click()
 def mode(title):return page.locator('.modes21 button').filter(has_text=title)
 mode('Ask on startup').wait_for()
 page.evaluate("document.documentElement.className='dark'")
 page.locator('.dp.dark').screenshot(path='artifacts/about21.png')
 assert 'aaPanel 8.0.x' in page.locator('.about20').inner_text()
 assert page.locator('.about20 a').count()==4
 page.once('dialog',lambda d:d.dismiss())
 mode('Automatic updates').click()
 assert 'enable' not in calls
 page.once('dialog',lambda d:d.accept())
 mode('Automatic updates').click()
 page.locator('.modes21 .sel').filter(has_text='Automatic updates').wait_for()
 mode('Manual').click()
 page.locator('.modes21 .sel').filter(has_text='Manual').wait_for()
 page.get_by_text('Check for updates').click()
 page.locator('.about20 button.green').wait_for()
 assert calls[-3:]==['enable','disable','check'],calls
 page.set_viewport_size({'width':420,'height':800})
 assert page.locator('.about20').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
 # Simulate a host jQuery transport which ignores its own timeout.
 page.evaluate("window.jQuery={ajax:()=>new Promise(()=>{})}")
 page.get_by_text('Check for updates').click()
 page.get_by_text('Request timed out.',exact=False).wait_for(timeout=7500)
 assert mode('Manual').is_enabled()
 page.evaluate("delete window.jQuery")
 page.get_by_text('Refresh status').click()
 page.locator('.modes21 .sel').filter(has_text='Ask on startup').wait_for()
 toggle=page.locator('.keep25 input')
 page.once('dialog',lambda d:d.dismiss())
 toggle.click()
 assert 'keep_two' not in calls and not toggle.is_checked()
 page.once('dialog',lambda d:d.accept())
 toggle.click()
 page.locator('.keep25 input:checked').wait_for()
 toggle.click()
 page.locator('.keep25 input:not(:checked)').wait_for()
 assert calls[-2:]==['keep_two','keep_all']
 assert not errors,errors
 b.close()
srv.shutdown()
shutil.rmtree(tmp)
