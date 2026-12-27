"""Switching sections must preserve the shared panel chrome and typography."""
from fixture_wizard import *
setup()
scan()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
 p=b.new_page()
 p.set_default_timeout(7000)
 p.goto('http://127.0.0.1:%s'%srv.server_port)
 p.locator('.cards15 button').first.wait_for()
 for theme in ['light','dark']:
  p.evaluate('t=>document.documentElement.className=t',theme)
  p.locator('.dp.dark' if theme=='dark' else '.dp:not(.dark)').wait_for()
  for width in [940,1600]:
   p.set_viewport_size(dict(width=width,height=920))
   baseline=None
   for tab in ['home','areas','plan','settings']:
    p.locator('[data-nav='+tab+']').click()
    p.locator('[data-nav='+tab+'].sel').wait_for()
    chrome=p.locator('.dp').evaluate("""root=>['header','nav','[data-nav=home]','main'].map(q=>{
      const s=getComputedStyle(root.querySelector(q))
      return [s.fontFamily,s.fontSize,s.fontWeight,s.lineHeight,s.padding,s.getPropertyValue('--bg'),s.getPropertyValue('--card'),s.getPropertyValue('--g')]
    })""")
    if baseline is None:baseline=chrome
    assert chrome==baseline,(theme,width,tab,chrome,baseline)
    if tab=='home':
     for selector,size in [('.grid h2',17),('.scopeRC b',18),('.hero .scanNow',16),('.dash .facts>div',13)]:
      assert p.locator(selector).first.evaluate('el=>getComputedStyle(el).fontSize')==str(size)+'px',selector
 b.close()
srv.shutdown()
shutil.rmtree(tmp)
print('Shared panel typography, spacing and palette OK')
