exec(open('wizard_test.py').read().split('setup();j=scan()')[0])
p=file.with_name('areas.py')
p.write_text(p.read_text().replace('    x=path.lower();',f'    if path.startswith({str(f)!r}+"/"):path=path[{len(str(f))}:]\n    x=path.lower();'))
j=scan()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=__import__('os').getenv('CHROMIUM') or None)
 page=b.new_page(viewport={'width':1350,'height':950});page.set_default_timeout(5000)
 errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
 def click(t):page.get_by_text(t,exact=True).first.click()
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 click('Review cleanup options')
 page.get_by_text('No standard cleanup items found.',exact=False).wait_for()
 assert not page.get_by_text('Show results',exact=True).count()
 page.close()
 protected=[add(x) for x in ['var/cache/apt/archives/test.deb','boot/vmlinuz-5.0','var/log/journal/abc/system@abc.journal','tmp/stuff','www/server/php/82/src/foo.o','www/server/nginx/objs/a.o','var/lib/docker/buildkit/a','www/wwwroot/alice-secret.test/wp-content/cache/wp-rocket/foo.html','var/lib/mysql/mysql-bin.000001','www/backup/site/copy1.zip','www/backup/site/copy2.zip','www/Recycle_bin/foo']]
 gz=b'\x1f\x8b\x08';pk=b'PK\x03\x04'
 targets=[add('www/server/panel/logs/a.log.1.gz',gz),add('root/.cache/pip/wheels/ab/cd/ef/'+'a'*50+'/mine.whl',pk),add('root/.npm/_logs/2026-01-01T10_10_10_123Z-debug-0.log'),add('root/.cache/composer/files/vendor/module/'+'a'*40+'.zip',pk),add('var/lib/systemd/coredump/core.svc.0.'+'b'*32+'.1234.1234.zst',b'\x28\xb5\x2f\xfd'),add('var/cache/man/cat1/test.1.gz',gz)]
 protected.append(add('var/cache/man/cat1/recent.1.gz',gz,1))
 j=scan();s=api('job_status');assert len(s['areas'])==16 and all(g['count'] for g in s['areas']),[g['id'] for g in s['areas'] if not g['count']]
 assert s['survey']['sameSize']==2
 result=op('wiz_files');rows=result['rows'];print([x['group'] for x in rows],result.get('reasons'))
 assert set(x['group'] for x in rows)=={'panel','pip','npm','composer','crash','man'}
 for mode in ('smart','anon'):
  rep=api('report',privacy=mode)
  assert 'alice-secret' not in str(rep) and str(f) not in str(rep)
  assert len(json.loads(rep['json'])['areas'])==16 and rep['text'] and rep['csv']
 assert not plugin.report(types.SimpleNamespace(privacy='full'))['ok']
 assert 'alice-secret' in api('report',privacy='full',consent='LOCAL')['json']
 page=b.new_page(viewport={'width':1350,'height':950});page.set_default_timeout(5000)
 page.on('pageerror',lambda e: errors.append(str(e)))
 page.goto('http://127.0.0.1:%s'%srv.server_port)
 click('View details')
 page.locator('.area11 tbody tr').first.wait_for()
 assert page.locator('.area11 tbody tr').count()==16
 page.screenshot(path='artifacts/areas11.png')
 click('Export')
 sel=page.get_by_label('Report privacy')
 sel.select_option('confirm');click('Show full paths')
 click('JSON')
 page.locator('.dialog pre').filter(has_text='alice-secret').wait_for()
 sel.select_option('anon')
 assert 'alice-secret' not in page.locator('.dialog pre').inner_text()
 assert not errors,errors
 b.close()
op('options',options=json.dumps(dict(enabled=True,root=str(f))),confirm='ENABLE')
a=op('wiz_check',keys=json.dumps([x['token'] for x in rows]),mode='advanced')['approval']
op('wiz_run',approval=a,confirm='EXECUTE',consent='YES',rebuild='YES',restore='YES',retention='YES')
t=wait()
assert all(x.exists() for x in protected) and not any(x.exists() for x in targets),t
print('16 areas, zero results, three privacy levels, 6 rules OK')
srv.shutdown();shutil.rmtree(tmp)
