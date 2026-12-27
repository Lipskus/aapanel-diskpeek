"""No Flask, HTTP server, source patching or live cron. Use a disposable adapter."""
from pathlib import Path
import tempfile,sys,time,types,os,signal
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'diskpeek'/'diskpeek_runtime'))
import engine as e, updates as u
from types import SimpleNamespace as Args

with tempfile.TemporaryDirectory() as tmp:
    e.DATA=tmp
    u.CRON=Path(tmp)/'cron'
    u.ROOT=Path(tmp)/'plugin'
    u.ROOT.mkdir()
    adapter=e.runtime()
    # Do not let a regression in the lock primitives hang CI.
    signal.alarm(5)
    for name in ('api','review','update','image-tags','execution','update-submit'):
        with e.c.lock(e.p(name+'.lock')):
            started=time.monotonic()
            try:
                if name=='api':e.handle('bootstrap',Args())
                else:
                    with e.c.lock(e.p(name+'.lock'),True):raise AssertionError('lock bypassed')
            except BlockingIOError:pass
            assert time.monotonic()-started<.5
    with e.c.lock(e.p('api.lock')):
        try:u.public(adapter,'enable')
        except BlockingIOError:pass
        else:raise AssertionError('concurrent mode change')
        assert not u.CRON.exists()
        assert 'current' in u.public(adapter,'status')
    def check_index(adapter,repair):
        with e.c.lock(e.p('api.lock'),False):return True
    with patch.object(e.health,'inspect',side_effect=check_index):
        for op in ('index_check','index_repair'):
            args=Args(operation=op,confirm='ISOLATE')
            assert e.handle('operations',args)
            with e.c.lock(e.p('index-check.lock'),False):
                try:e.handle('operations',args)
                except BlockingIOError:pass
                else:raise AssertionError('duplicate index inspection')
    signal.alarm(0)
    with patch.object(e.ops,'launch') as launch,patch.object(u,'latest',side_effect=TimeoutError()) as network:
        task=u.public(adapter,'startup')
        assert task['pending'] and not network.called
        assert u.public(adapter,'check')['requestId']==task['requestId']
        assert launch.call_count==1
        u.worker(adapter,task['requestId'])
        assert 'timeout' in u.public(adapter,'status')['error']
        assert not u.public(adapter,'startup').get('pending')
        assert network.call_count==1
        task=u.public(adapter,'check')
        stale=e.c.read(e.p('update-job.json'))
        stale['started']-=70
        e.c.write(e.p('update-job.json'),stale)
        assert 'responding' in u.public(adapter,'status')['error']
    # Recover an interrupted plan from the small append-only step log.
    t=dict(id='fixture',state='running',done=0,current=123,steps=[dict(status='Pending')])
    e.c.write(e.p('execution.json'),t)
    t['steps'][0].update(status='Running',ts=time.time())
    e.ops.progress(adapter,t,0)
    assert e.ops.replay(adapter,e.c.read(e.p('execution.json')))['steps'][0]['status']=='Running'
    t['id']='other'
    assert e.ops.replay(adapter,dict(t,steps=[dict(status='Pending')]))['steps'][0]['status']=='Pending'
print('Nonblocking panel locks, deduplication, timeout and progress isolation OK')
