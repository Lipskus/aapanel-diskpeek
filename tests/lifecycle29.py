"""Reopen the bundled app, simulate host transport failure and check cleanup."""
from fixture_wizard import *
setup()
scan()
errors=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
 page=b.new_page(viewport=dict(width=1280,height=860))
 page.set_default_timeout(10000)
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 page.locator('.hero .big:enabled').wait_for()
 page.evaluate("""() => {
   window.code29 = document.querySelector('script').textContent
   window.aborted29=0
 }""")
 for i in range(12):
  page.locator('[data-nav=settings]').click()
  page.get_by_text('Updates · About DiskPeek',exact=True).click()
  page.locator('.modes21 button:enabled').first.wait_for()
  page.evaluate("""()=>{window.jQuery={ajax:()=>({abort(){window.aborted29++},then(){}})}}""")
  page.get_by_text('Check for updates',exact=True).click()
  page.locator('#diskpeek02').evaluate('el=>el.remove()')
  page.wait_for_function('n=>window.aborted29>=n',arg=i+1)
  page.evaluate("""()=>{delete window.jQuery
   const host=document.createElement('div')
   host.id='diskpeek02'
   document.body.appendChild(host)
   const script=document.createElement('script')
   script.textContent=window.code29
   document.body.appendChild(script)
   script.remove()
  }""")
  page.locator('.hero .big:enabled').wait_for()
  assert page.locator('.dp').count()==1
 assert not errors,errors
 b.close()
srv.shutdown()
shutil.rmtree(tmp)
print('12 close and reopen cycles with hanging host requests OK')
