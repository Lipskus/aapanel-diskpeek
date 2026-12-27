exec(open('test.py').read().split('with sync_playwright()')[0])
import socket,sqlite3
mod=base/'diskpeek_runtime/services.py'
mod.write_text(mod.read_text().replace("PANEL='/www/server/panel/data'","PANEL="+repr(str(tmp))).replace("SOCKET='/var/run/docker.sock'","SOCKET="+repr(str(tmp/'docker.sock'))))
(f/'site/wp-content/uploads').mkdir(parents=True)
(f/'site/wp-content/uploads/demo.jpg').write_bytes(b'x'*32768)
db=sqlite3.connect(tmp/'default.db')
db.execute('create table sites (name text,path text)')
db.executemany('insert into sites values(?,?)',[('example.org',str(f/'site')),('alias.test',str(f/'site')),('sub.test',str(f/'site/wp-content'))])
db.commit();db.close()
def scan():
 j=api('start_scan',root=str(f))
 for _ in range(100):
  time.sleep(.1)
  if api('job_status')['state']=='done': return
 raise Exception('scan timeout')
scan()
assert api('docker_stats').get('unavailable')
(f/'logs/next.log').write_bytes(b'x'*131072)
(f/'needle.txt').unlink()
scan()
a=api('compare')
print(a['new']-a['old'])
assert any(x['name']=='needle.txt' and x['status']=='Gone' for x in a['rows'])
assert api('compare',path=str(f/'logs'))['rows'][0]['delta']==131072
s=api('sites')
assert s['total']==32768 and len(s['rows'])==2 and s['rows'][0]['aliases']==['alias.test']
import http.client,io
def request(self,method,path,**kwargs):
 assert (method,path)==('GET','/system/df')
def response(self):
 raw=json.dumps(dict(LayersSize=1000000000,Images=[dict(Id='sha256:12345',RepoTags=['nginx:stable'],Size=400000000,SharedSize=12000000,Containers=0)],Containers=[dict(Id='abc',Names=['/web'],ImageID='sha256:12345',State='exited',SizeRw=500,Labels={'secret':'never-send-this'})],Volumes=[dict(Name='data',Driver='local')])).encode()
 stream=io.BytesIO(raw)
 stream.status=200
 return stream
http.client.HTTPConnection.request=request
http.client.HTTPConnection.getresponse=response
data=api('docker_stats')
assert 'never-send-this' not in str(data) and data['images'][0]['refs']==1 and data['images'][0]['unique']==388000000
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=__import__('os').getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1270,'height':910});page.set_default_timeout(5000)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 page.get_by_text('Analyzer',exact=True).click();page.locator('select[aria-label="Specialized view"]').select_option('sites')
 page.get_by_text('WordPress',exact=True).first.wait_for()
 page.locator('select[aria-label="Specialized view"]').select_option('docker')
 page.get_by_text('nginx:stable',exact=True).wait_for()
 page.get_by_text('Projects (1)',exact=True).click()
 page.get_by_text('Unassigned',exact=True).wait_for()
 page.get_by_text('History',exact=True).click()
 page.get_by_text('Compare scans',exact=True).click()
 page.locator('tbody tr').filter(has_text='logs').first.click()
 page.get_by_text('next.log',exact=False).first.wait_for()
 assert not errors,errors
 b.close()
shutil.rmtree(tmp)
print('SERVICES OK')
