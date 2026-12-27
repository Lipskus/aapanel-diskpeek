exec(open('wizard_test.py').read().split('setup();j=scan()')[0])
setup()
api('operations',operation='options',options=json.dumps(dict(root=str(f))))
assert not api('updates',actionName='status')['available']
assert not plugin.updates(types.SimpleNamespace(actionName='daily'))['ok']
sys.modules['flask'].request.headers.clear()
assert not plugin.updates(types.SimpleNamespace(actionName='enable'))['ok']
sys.modules['flask'].request.headers['X-DiskPeek']='1'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1366,'height':930})
 page.set_default_timeout(4000)
 errors=[]
 page.on('pageerror',lambda e: errors.append(str(e)))
 calls=[]
 def route(r):
  if 's=updates' not in r.request.url:return r.continue_()
  action=urllib.parse.parse_qs(r.request.post_data)['actionName'][0]
  calls.append(action)
  r.fulfill(json={'ok':True,'data':dict(current='0.20.0',enabled=action=='enable',available=action=='check',latest='0.21.0' if action=='check' else '',checked=0)})
 page.route('**/plugin?**',route)
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 page.evaluate("document.documentElement.className='dark'")
 page.locator('[data-nav=settings]').click()
 page.get_by_text('About DiskPeek',exact=True).first.click()
 toggle=page.get_by_role('switch')
 toggle.wait_for()
 page.wait_for_timeout(300)
 assert page.locator('.about20 a').count()==4
 assert not toggle.is_checked()
 page.locator('.dp').screenshot(path='artifacts/about.png')
 page.once('dialog',lambda d:d.dismiss())
 toggle.click()
 assert calls==['status'] and not toggle.is_checked()
 page.once('dialog',lambda d:d.accept())
 toggle.click()
 page.locator('[role=switch]:checked').wait_for()
 toggle.click()
 page.locator('[role=switch]:not(:checked)').wait_for()
 page.get_by_text('Check for updates').click()
 page.get_by_text('Install update',exact=False).first.wait_for()
 assert calls==['status','enable','disable','check']
 page.set_viewport_size({'width':420,'height':800})
 assert page.locator('.about20').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
 assert not errors,errors
 b.close()
srv.shutdown()
shutil.rmtree(tmp)
