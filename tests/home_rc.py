"""Regression for a crowded map, zero recovery and a failed scan submission."""
from fixture_wizard import *
setup()
scan()
categories=dict(zip(['System','Containers','Database software','Websites','Other','Databases','Logs','PHP','aaPanel','Temporary','Trash'],[5390,3710,3170,2050,740,682,453,90,40,13,1]))
starts=[]
def route(r):
 if 's=start_scan' in r.request.url:
  starts.append(urllib.parse.parse_qs(r.request.post_data))
  return r.fulfill(json=dict(ok=False,error='Test scan failure'))
 resp=r.fetch()
 result=resp.json()
 if result.get('ok'):
  data=result['data']
  if 's=bootstrap' in r.request.url:
   for j in [data['job'],*data['history']]:
    j.update(categories={k:v*1024**2 for k,v in categories.items()},bytes=sum(categories.values())*1024**2,count=473212)
  if 'operation=status' in (r.request.post_data or ''):
   data['task']=dict(id='previous',wizard=True,created=int(time.time())-60,state='done',before=0,after=1024**3,steps=[])
  if 'wiz_files' in (r.request.post_data or '') or 'wiz_images' in (r.request.post_data or ''):
   data.update(rows=[],stats={})
 r.fulfill(response=resp,body=json.dumps(result).replace(str(f),'/'))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
 p=b.new_page()
 p.set_default_timeout(7000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.route('**/plugin?**',route)
 p.goto('http://127.0.0.1:%s'%srv.server_port)
 p.get_by_text('No cleanup candidates',exact=True).wait_for()
 assert p.locator('.cards15').count()==0
 p.locator('.lastRC').filter(has_text='1 GiB freed').wait_for()
 assert p.locator('.rankRC').count()>0
 assert p.locator('.rankRC i i').first.evaluate('e=>e.style.width')=='100%'
 assert not p.locator('header .green').count()
 for width in (390,800,940,1366):
  p.set_viewport_size(dict(width=width,height=960))
  p.wait_for_timeout(200)
  assert p.locator('.hero .scanNow').bounding_box()['height']>=52
  assert p.locator('.map .tile').count()==5
  assert p.locator('.map .tile').evaluate_all("""ts=>ts.every(t=>t.title && t.getAttribute('aria-label')===t.title && [...t.querySelectorAll('b,span')].every(x=>!x.clientWidth || (x.scrollWidth<=x.clientWidth+1 && x.getBoundingClientRect().bottom<=t.getBoundingClientRect().bottom+1)))"""),width
  assert p.locator('main').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
  assert 'NaN' not in p.locator('.dp').inner_text()
 p.locator('.tile[title^="Other categories"]').click()
 p.locator('.mapKey button').first.wait_for()
 assert p.locator('.mapKey button').count()==len(categories)
 p.locator('[data-nav=home]').click()
 p.locator('.scanNow').click()
 p.locator('main [role=alert]').first.wait_for()
 assert starts[0]['mode']==['full']
 p.locator('.scanOptions').click()
 p.get_by_text('Start full scan',exact=True).click()
 p.locator('.dialog [role=alert]').filter(has_text='Test scan failure').wait_for()
 assert len(starts)==2 and not errors,errors
 b.close()
print('Responsive map, zero recovery and scan failure OK')
