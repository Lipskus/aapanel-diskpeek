"""Offline release checks. No system timer or running aaPanel required."""
from pathlib import Path
import hashlib
import io
import json
import os
import sys
import tempfile
import types
from unittest.mock import patch
import zipfile

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project / 'diskpeek' / 'diskpeek_runtime'))
import common
import updates as u


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('Expected refusal')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def repack(name, data):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as archive:
        z = zipfile.ZipInfo(name)
        z.external_attr = 0o100644 << 16
        archive.writestr(z, data)
    return b.getvalue()


data = (project / 'dist/diskpeek.zip').read_bytes()
v = u.installed()
with tempfile.TemporaryDirectory() as work:
    parent = Path(work)
    u.ROOT = u.BASE = parent / 'diskpeek'
    u.CRON = parent / 'timer'
    db = parent / 'state'
    db.mkdir(mode=0o700)
    e = types.SimpleNamespace(c=common, p=lambda name:str(db/name), jobs=lambda:[], ACTIVE=('queued','running'))
    assert u.stage(data,digest(data),v,parent) == u.ROOT
    for p in u.ROOT.rglob('*'):
        if p.is_file():
            assert p.read_bytes()==(project/p.relative_to(parent)).read_bytes(), p
    u.smoke(u.ROOT)
    # A fresh digest alone cannot prove all three components share one build.
    for member in ('info.json', 'diskpeek_main.py', 'index.html'):
        buf = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(data)) as original, zipfile.ZipFile(buf,'w') as changed:
            for item in original.infolist():
                body = original.read(item)
                if item.filename == 'diskpeek/' + member:
                    assert v.encode() in body
                    body = body.replace(v.encode(), b'8.0.0')
                changed.writestr(item, body)
        mixed = buf.getvalue()
        target = '8.0.0' if member == 'info.json' else v
        with tempfile.TemporaryDirectory() as isolated:
            rejects(lambda:u.stage(mixed,digest(mixed),target,Path(isolated)))
    rejects(lambda:u.stage(data,'0'*64,v,parent))
    rejects(lambda:u.version('2.2.1-rc1'))
    bad = repack('diskpeek/../outside',b'no')
    rejects(lambda:u.stage(bad,digest(bad),v,parent))
    assert not (parent/'outside').exists()
    assert not u.enabled()
    u.CRON.write_text('other timer')
    rejects(lambda:u.schedule(False))
    u.CRON.unlink()
    u.trusted=lambda:None
    exists=os.path.exists
    with patch('os.path.exists',side_effect=lambda p:p=='/usr/sbin/cron' or exists(p)):
        u.schedule(True)
    assert u.enabled() and '17 4 * * * root' in u.CRON.read_text()
    u.schedule(False)
    assert not u.enabled()
    if '-rc.' in v:
        rejects(lambda:u.version(v))
        assert u.version('0.29.0') < u.installed_version(v) < u.version(v.split('-')[0])
        assert u.installed_version('1.0.0-rc.2') > u.installed_version('1.0.0-rc.1')
        # Simulate the future stable asset locally. Never publish this fixture.
        from fixture_release import stable_archive
        data,v=stable_archive(data)
        assert not u.status(e)['available']
    asset=dict(name='diskpeek.zip',browser_download_url='https://github.com/'+u.REPO+'/releases/download/v'+v+'/diskpeek.zip',
               state='uploaded',digest='sha256:'+digest(data))
    release=dict(tag_name='v'+v,draft=False,prerelease=False,assets=[asset])
    u.fetch=lambda url,limit:json.dumps(release).encode() if url==u.API else data
    assert u.latest()[0]==v
    asset['browser_download_url']+='-other'
    rejects(u.latest)
    asset['browser_download_url']=asset['browser_download_url'][:-6]
    release['prerelease']=True
    rejects(u.latest)
    release['prerelease']=False
    with patch.object(u,'latest',wraps=u.latest) as query:
        assert u.handle(e,'startup')['mode']=='notify'
        u.handle(e,'startup')
        assert query.call_count==1
        u.handle(e,'disable')
        common.write(e.p('updates.json'),{})
        assert u.handle(e,'startup')['mode']=='manual' and query.call_count==1
        u.handle(e,'notify')
        u.handle(e,'startup')
        assert query.call_count==2
    assert u.handle(e,'check')['available']==(u.installed()!=v)
    rejects(lambda:u.deploy(e,'0.0.0','',digest(data),False))
    info=u.ROOT/'info.json'
    info.write_text(json.dumps(dict(name='diskpeek',versions='0.19.0')))
    with patch.object(u.shutil,'disk_usage',return_value=types.SimpleNamespace(free=1024)):
        assert '64 MiB' in u.handle(e,'install',v)['error']
        assert u.installed()=='0.19.0'
    assert u.handle(e,'check')['available']
    assert u.handle(e,'daily')['error'] and u.installed()=='0.19.0'
    assert u.handle(e,'install','9.0.0')['error']
    e.jobs=lambda:[dict(state='running')]
    assert u.handle(e,'install',v)['error'] and u.installed()=='0.19.0'
    e.jobs=lambda:[]
    with patch.object(u,'smoke',side_effect=[None,RuntimeError()]):
        assert 'restored' in u.handle(e,'install',v)['error'] and u.installed()=='0.19.0'
    def drift_after_swap(folder):
        if folder == u.ROOT:
            html = folder/'index.html'
            html.write_bytes(html.read_bytes().replace(v.encode(), b'8.0.0'))
    with patch.object(u,'smoke',side_effect=drift_after_swap):
        assert 'restored' in u.handle(e,'install',v)['error']
        assert u.installed()=='0.19.0'
        assert (u.ROOT/'index.html').read_bytes()==(project/'diskpeek/index.html').read_bytes()
    u.CRON.write_text(u.MARKER+'\n')
    result=u.handle(e,'daily')
    assert result['current']==v and not result['error'],result
    assert json.loads((Path(result['backup'])/'info.json').read_text())['versions']=='0.19.0'
    assert not result['available']
print('Release validation, timer, update and rollback OK')
