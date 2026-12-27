exec(open('test.py').read().split('with sync_playwright()')[0])
import sqlite3
from unittest.mock import patch
m=file.with_name('services.py')
m.write_text(m.read_text().replace("PANEL='/www/server/panel/data'","PANEL="+repr(str(tmp))))
with sqlite3.connect(tmp/'default.db') as db:
 db.execute('create table sites (name text,path text)')
 db.execute('insert into sites values(?,?)',('private.test',str(f/'site')))
site=f/'site/wp-content/uploads/2026'
site.mkdir(parents=True)
def scan(i):
 (site/'private.png').write_bytes(b'x'*i*65536)
 j=api('start_scan',root=str(f))
 for _ in range(100):
  time.sleep(.05)
  if api('job_status')['state']=='done':return j['id']
 raise Exception(api('job_status'))
a=scan(1)
assert api('operations',operation='baseline',job=a)['baseline']==a
b,c,d=[scan(i) for i in [2,3,4]]
assert [x['id'] for x in api('bootstrap')['history']]==[d,c,a]
assert api('compare',before=a,after=d)['new']-api('compare',before=a,after=d)['old']==196608
assert api('compare',before=a,after=d)['top'][0]['path']==str(site/'private.png')
assert not plugin.compare(types.SimpleNamespace(before=b,after=d))['ok']
r=api('sites')['rows'][0]
assert r['delta']==196608
assert api('sites',site=r['id'])['groups'][0]['items'][0]['name']=='private.png'
report=api('report')['text'];assert 'Change since' in report and 'private' not in report and str(f) not in report
with patch('shutil.disk_usage',return_value=types.SimpleNamespace(free=64*1024**2)):
 assert api('bootstrap')['emergency']
 assert not plugin.compare(types.SimpleNamespace())['ok']
 assert not plugin.start_scan(types.SimpleNamespace(root=str(f)))['ok']
 assert not plugin.operations(types.SimpleNamespace(operation='verify'))['ok']
with sync_playwright() as pw:
 bws=pw.chromium.launch(executable_path=__import__('os').getenv('CHROMIUM') or None)
 page=bws.new_page(viewport={'width':1180,'height':920});page.set_default_timeout(4500)
 errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 def click(s):page.get_by_text(s,exact=True).first.click()
 click('History')
 rows=page.locator('.history9 tbody tr')
 rows.nth(0).locator('input').check();rows.nth(2).locator('input').check()
 assert rows.nth(1).locator('input').is_disabled()
 page.screenshot(path='artifacts/history09.png')
 click('Compare scans')
 page.get_by_text('Comparison summary').wait_for()
 page.screenshot(path='artifacts/compare09.png')
 click('Analyzer');page.locator('select[aria-label="Specialized view"]').select_option('sites');click('Analyze WordPress')
 page.locator('.wp9 summary').first.click();page.get_by_text('private.png',exact=True).wait_for()
 page.screenshot(path='artifacts/sites09.png')
 click('History');click('Unpin');page.get_by_text('Unpin').wait_for(state='hidden')
 assert not api('bootstrap')['baseline']
 assert not errors,errors
 bws.close()
scan(5);assert len(api('bootstrap')['history'])==2
print('History, site, report and emergency OK')
srv.shutdown();shutil.rmtree(tmp)
