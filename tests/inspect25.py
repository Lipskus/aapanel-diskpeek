from fixture_wizard import *
import sqlite3
setup()
for n in range(340):
 add('var/cache/man/cat1/probe%d.1.gz'%n,b'\x1f\x8b\x08')
j=scan()
with sqlite3.connect(tmp/'state'/(j+'.db')) as db:
 def key(name):return db.execute('select id from items where name=?',(name,)).fetchone()[0]
 name=db.execute("select name from items where name like 'probe%' order by id desc limit 1").fetchone()[0]
 choice=key(name)
 assert op('wiz_item',item=key('needle.txt'))['why']=='Outside cleanup rules'
 assert 'Too recent' in op('wiz_item',item=key('apt.conf.young1'))['why']
assert op('wiz_item',item=choice)['row']['key']==str(choice)
assert str(choice) not in [r['key'] for r in op('wiz_files',paged='1')['rows']]
blocked('wiz_item',item='../')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1366,'height':930})
 page.set_default_timeout(10000)
 errors=[]
 page.on('pageerror',lambda e: errors.append(str(e)))
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 page.get_by_text('Partial analysis',exact=False).wait_for()
 page.locator('[data-nav=areas]').click()
 page.locator('.sub button').filter(has_text='Files').first.click()
 page.locator('.results input[type=search]').fill(name)
 page.locator('.items .name').filter(has_text=name).first.click()
 page.get_by_text('Check this file',exact=True).click()
 page.locator('.inspect25 button.green').click()
 page.get_by_text('Remove from plan',exact=True).wait_for()
 page.locator('[data-nav=plan]').click()
 page.get_by_text('Check plan',exact=True).click()
 page.get_by_text('Review cleanup plan',exact=True).wait_for()
 assert not errors,errors
 b.close()
srv.shutdown();shutil.rmtree(tmp)
print('Off-page file lookup, exclusion reason, selection and server approval OK')
