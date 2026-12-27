"""Simulate 50,000 candidates and count UI requests, without reading the server."""
from fixture_wizard import *
setup();j=scan()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1400,'height':970})
 page.set_default_timeout(7000)
 calls=[];errors=[];changed=False
 page.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  args=urllib.parse.parse_qs(r.request.post_data or '')
  if args.get('operation')!=['wiz_files']:return r.continue_()
  cursor=int(args['cursor'][0]);calls.append(cursor)
  stop=min(cursor+300,50000)
  rows=[dict(key=str(i),token='demo'+str(i),group='man',size=10,estimate=10,path='/demo/'+str(i),action='Delete') for i in range(cursor+1,stop+1)]
  if changed and not cursor:
   rows[0]['token']='changed'
   rows.pop(1)
  result=dict(rows=rows,stats={},cap=dict(free=1000000,total=2000000),notes=[],reasons={},skipped=0,page=dict(cursor=stop,more=stop<50000,checked=len(rows),excluded=[]))
  r.fulfill(json=dict(ok=True,data=result))
 page.route('**/plugin?**',route)
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 page.get_by_text('Partial analysis',exact=False).wait_for()
 page.get_by_role('button',name='Review cleanup options',exact=True).click()
 def click(t):page.get_by_text(t,exact=True).first.click()
 assert calls and set(calls)=={0},calls
 click('Add standard items (300)')
 click('Next files')
 page.get_by_text('File page 2',exact=False).wait_for()
 assert 'Selected 300 of 601' in page.locator('.select18').last.inner_text(),page.locator('.select18').last.inner_text()
 click('Previous files')
 page.get_by_text('File page 1',exact=False).wait_for()
 assert 'Selected 300 of 301' in page.locator('.select18').last.inner_text()
 assert calls[-2:]==[300,0] and not errors,(errors,calls)
 changed=True
 click('Next files')
 page.get_by_text('File page 2',exact=False).wait_for()
 click('Previous files')
 page.get_by_text('File page 1',exact=False).wait_for()
 assert 'Selected 298 of 300' in page.locator('.select18').last.inner_text()
 page.get_by_text('Changed or unavailable',exact=False).wait_for()
 assert not errors,errors
 b.close()
srv.shutdown();shutil.rmtree(tmp)
print('50k candidate simulation, paging and selection OK')
