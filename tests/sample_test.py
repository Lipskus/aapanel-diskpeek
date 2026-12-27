exec(open('test.py').read().split('class H(')[0])
mod=base/'diskpeek_runtime/diagnostics.py'
mod.write_text(mod.read_text().replace("('/var/log/','/www/wwwlogs/'","("+repr(str(f)+'/')+",'/www/wwwlogs/'"))
(f/'logs/a.log').write_text('2026-10-10 00:01:01 Error PRIVATE\n2026-10-10 00:01:05 Warning PRIVATE')
j=api('start_scan',root=str(f))
for _ in range(50):
 time.sleep(.1)
 if api('job_status')['state']=='done':break
r=api('diagnostics')
key=r['groups']['logs'][0]['key']
assert not plugin.diagnostics(types.SimpleNamespace(operation='sample',key=key))['ok']
rec=api('diagnostics',operation='sample',key=key,consent='YES')
assert 'PRIVATE' not in str(rec) and rec['sample']['groups']['Error']==1
print(rec)
shutil.rmtree(tmp)
