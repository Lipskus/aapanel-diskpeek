from fixture_wizard import *
from diskpeek_runtime import engine as e
from unittest.mock import patch
setup()
j=scan()
api('operations',operation='options',options=json.dumps(dict(root=str(f))))
for free,quick,full in [(47,True,True),(48,False,True),(127,False,True),(128,False,False)]:
 with patch.object(e.shutil,'disk_usage',return_value=types.SimpleNamespace(free=free*e.M)):
  for mode,blocked in [('quick',quick),('full',full)]:
   assert e.forecast(e.jobs(),mode)['blocked']==blocked
assert api('browse',job=j,view='files',q='/logs/a.log')['count']==1
for area in api('bootstrap')['job']['areas']:
 for k,(count,size,_) in area['parts'].items():
  result=api('browse',view='files',area=area['id'],part=k,job=j)
  assert (result['count'],result['total'])==(count,size)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1366,'height':930})
 page.set_default_timeout(7000)
 errors=[]
 page.on('pageerror',lambda e: errors.append(str(e)))
 def nav(t):page.locator('[data-nav='+t+']').click()
 def button(t):page.get_by_role('button',name=t,exact=True).first.click()
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 nav('areas')
 for label in ('Directories','Files'):
  page.locator('.sub button').filter(has_text=label).first.click()
  page.locator('.items tbody tr').first.wait_for()
  with page.expect_response('**/*s=browse'):
   page.locator('.results input[type=search]').fill('sample-')
  page.locator('.foot').filter(has_text='1 / 4').wait_for()
  button('Next')
  page.locator('.foot').filter(has_text='2 / 4').wait_for()
  with page.expect_response('**/*s=browse'):
   page.locator('[title=Refresh]').first.click()
  page.locator('.foot').filter(has_text='2 / 4').wait_for()
  assert 'Object not found' not in page.locator('main').inner_text()
  assert page.locator('.results input[type=search]').input_value()=='sample-'
  nav('plan')
  page.locator('[data-return-view]').click()
  page.locator('.foot').filter(has_text='2 / 4').wait_for()
  assert page.locator('.results input[type=search]').input_value()=='sample-'
 nav('settings')
 button('Exclusions')
 page.locator('textarea').fill('/www/wwwroot/example/cache')
 button('Local events')
 page.get_by_label('Warning (%)').fill('101')
 button('Save settings')
 page.get_by_text('Warning · enter',exact=False).first.wait_for()
 assert page.get_by_label('Warning (%)').input_value()=='101'
 button('Exclusions')
 assert page.locator('textarea').input_value()=='/www/wwwroot/example/cache'
 assert not errors,errors
 b.close()
t=dict(id='test-21',job=j,state='running',created=time.time()-60,steps=[dict(path='example',status='Running')])
e.c.write(e.p('execution.json'),t)
for _ in range(2):assert e.ops.taskstate(e.runtime())['state']=='interrupted'
assert len([r for r in e.c.read(e.p('cleanup.json'))['audit'] if r.get('run')==t['id']])==1
srv.shutdown();shutil.rmtree(tmp)
print('Index thresholds, path and area search, filtered refresh, invalid edits and interruption recovery OK')
