from fixture_wizard import *
from diskpeek_runtime.locale_panel import language,CODES
settings=tmp/'settings.json'
settings.write_text('{"default":"fra"}')
assert language(tmp)=='fra'
for key,expected in [('pl','en'),('fr-FR','fra'),('zh_TW','cht'),('invalid','en')]:
 (tmp/'language.pl').write_text(key)
 assert language(tmp)==expected
messages=json.loads(Path('../src/locales.json').read_text())
assert CODES==messages.keys()
import re
for template in [*Path('../src').glob('*.html'), *Path('../src').glob('*.ts')]:
 keys=set(re.findall(r"\btr\('([^']+)'\)",template.read_text()))
 assert keys<=messages['en'].keys(),(template,keys-messages['en'].keys())
setup()
scan()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
 page=b.new_page(color_scheme='dark')
 page.set_default_timeout(4000)
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  resp=r.fetch()
  data=resp.json()
  if 'bootstrap' in r.request.url:
   data['data'].update(language=key,host='hidden-demo-host',os='hidden-demo-os')
  r.fulfill(response=resp,body=json.dumps(data))
 page.route('**/plugin?**',route)
 page.add_init_script("localStorage.setItem('diskpeek.ui.theme','dark')")
 for key in [*messages,'pl']:
  d=messages.get(key,messages['en'])
  assert d.keys()==messages['en'].keys() and all(d.values())
  page.goto('http://127.0.0.1:%s'%srv.server_port)
  page.locator('[data-nav=areas]:enabled').wait_for()
  assert page.locator('[data-nav=home]').inner_text().strip()==d['Overview'],key
  assert 'hidden-demo' not in page.locator('.dp').inner_text()
  assert 'root' in d['Allow DiskPeek to download and install stable GitHub releases as root every day without further confirmation?']
  assert d['Request timed out'] in d['Request timed out. Refresh status before retrying.']
  assert 'EXECUTE' in d['Approve the entire plan. Type EXECUTE'] and 'ENABLE' in d['Type ENABLE']
  assert d['Estimated recovery'] in page.locator('.hero h2').inner_text()
  page.locator('[data-nav=plan]').click()
  page.locator('.stage10-2').wait_for()
  assert d['Check plan'] in page.locator('.select18 .green').inner_text()
  assert page.locator('.dp').get_attribute('dir')==('rtl' if key in ['ar','fa'] else 'ltr')
  page.locator('.dp:not(.dark)').wait_for()
  page.evaluate("document.documentElement.classList.add('dark')")
  page.locator('.dp.dark').wait_for()
  page.evaluate("document.documentElement.classList.remove('dark')")
  page.locator('.dp:not(.dark)').wait_for()
  page.locator('[data-nav=settings]').click()
  assert not page.locator('button[title*="theme" i]').count()
 page.unroute_all(behavior='wait')
 assert not errors,errors
 b.close()
print('Panel languages, fallback and theme updates OK')
