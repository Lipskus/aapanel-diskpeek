"""Crash disposable child processes only. No real panel, cron or system files."""
from fixture_wizard import *
state=tmp/'state'
def until(fn):
 for _ in range(250):
  x=fn()
  if x:return x
  time.sleep(.04)
 raise TimeoutError('worker did not reach checkpoint')
# Terminate the isolated scanner after acquiring its lock and writing state.
source=file.read_text()
assert 'walk(fd,root,0,0)' in source
file.write_text(source.replace('walk(fd,root,0,0)',"os._exit(27)"))
bad=api('start_scan',root=str(f))
meta=state/(bad['id']+'.json')
until(lambda:json.loads(meta.read_text())['state']=='running')
time.sleep(.12)
job=json.loads(meta.read_text())
job['created']-=30
meta.write_text(json.dumps(job))
assert until(lambda:api('bootstrap')['job']['state']=='failed')
file.write_text(source)
for i in range(3):add('var/cache/man/cat1/x%d.1.gz'%i,b'\x1f\x8b\x08')
for i in range(10000):(f/('bench-%05d'%i)).touch()
t=time.monotonic()
j=scan()
print('Scan seconds',round(time.monotonic()-t,3),'index bytes',(state/(j+'.db')).stat().st_size)
op('options',options=json.dumps(dict(enabled=True,root=str(f))),confirm='ENABLE')
rows=op('wiz_files')['rows']
assert len(rows)==3
params=dict(keys=json.dumps([r['token'] for r in rows]),mode='safe')
wizard=file.with_name('wizard.py')
original=wizard.read_text()
# Hold validation in a synthetic wait while other panel calls continue.
wizard.write_text(original.replace("        keys=json.loads", """        open(e.p('checking'),'w').close()
        for _ in range(200):
            if os.path.exists(e.p('resume')):break
            time.sleep(.02)
        keys=json.loads"""))
results=[]
thread=threading.Thread(target=lambda:results.append(op('wiz_check',**params)))
thread.start()
until(lambda:(state/'checking').exists())
assert api('bootstrap')['usable']==j
assert op('status')['options']['enabled']
blocked('wiz_check',**params)
(state/'resume').touch()
thread.join()
approval=results[0]['approval']
# Exit after unlink but before committing the first completion record.
assert "r['result']='File deleted'" in original
wizard.write_text(original.replace("r['result']='File deleted'","os._exit(28)"))
op('wiz_run',approval=approval,consent='YES',confirm='EXECUTE')
until(lambda:not Path(rows[0]['path']).exists())
time.sleep(.12)
task=state/'execution.json'
data=json.loads(task.read_text())
data['created']-=30
task.write_text(json.dumps(data))
result=until(lambda:(t if (t:=op('status')['task'])['state']=='interrupted' else None))
assert [r['status'] for r in result['steps']]==['Checking','Skipped','Skipped']
assert 'Unknown outcome' in result['steps'][0]['result']
blocked('wiz_run',approval=approval,consent='YES',confirm='EXECUTE')
assert all(Path(r['path']).exists() for r in rows[1:])
# Mock storage exhaustion only in the copied engine.
file.write_text(source.replace('def emergency():','def emergency():\n    return True'))
assert api('bootstrap')['emergency']
blocked('wiz_check',**params)
assert not plugin.start_scan(types.SimpleNamespace(root=str(f),mode='full'))['ok']
assert api('browse',job=j,view='files')['rows']
srv.shutdown()
shutil.rmtree(tmp)
print('Interrupted scan and cleanup, concurrent status, plan replay and emergency mode OK')
