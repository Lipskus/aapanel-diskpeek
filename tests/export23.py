from fixture_wizard import *
setup()
j=scan()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1366,'height':930})
 page.set_default_timeout(10000)
 errors=[];downloads=[];held=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('download',lambda d:downloads.append(d))
 hold=False
 def route(r):
  args=urllib.parse.parse_qs(r.request.post_data or '')
  if args.get('operation')!=['wiz_files']:return r.continue_()
  if hold:held.append(r);return
  data=r.fetch().json()
  if data.get('code')=='busy':return r.fulfill(json=data)
  data['data']['page'].update(more=True,cursor=300)
  r.fulfill(json=data)
 page.route('**/plugin?**',route)
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 page.get_by_text('Partial analysis',exact=False).wait_for()
 page.get_by_text('Export',exact=True).first.click()
 hold=True
 with page.expect_request(lambda r:'operation=wiz_files' in (r.post_data or '')):
  page.get_by_text('Analysis · anonymous JSON').click()
 page.get_by_text('Cancel',exact=True).first.click()
 assert len(held)==1
 held.pop().continue_()
 page.wait_for_timeout(600)
 assert not downloads and not errors,(downloads,errors)
 b.close()
srv.shutdown();shutil.rmtree(tmp)
print('Cancelled export never downloads the late response')
