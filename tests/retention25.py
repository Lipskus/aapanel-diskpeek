"""Only disposable private backup directories in a fresh fake plugin parent."""
from pathlib import Path
from types import SimpleNamespace
import sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'diskpeek'/'diskpeek_runtime'))
import common,updates as u
with tempfile.TemporaryDirectory() as tmp:
    parent=Path(tmp)
    u.ROOT=parent/'diskpeek'
    u.CRON=parent/'cron'
    adapter=SimpleNamespace(c=common,p=lambda name:str(parent/name))
    def make(i,register=True):
        folder=parent/('.diskpeek-backup-0.25.0-%08d'%i)
        folder.mkdir(mode=0o700)
        plugin=folder/'diskpeek'
        plugin.mkdir()
        (plugin/'info.json').write_text('{}')
        if register:u.remember_backup(adapter,plugin)
        return folder
    unknown=make(8,False)
    (unknown/'diskpeek/local.conf').write_text('custom')
    assert u.snapshot(unknown) is None
    old=make(0,False)
    first,changed,linked,other=[make(i) for i in range(1,5)]
    assert first.is_dir()
    (changed/'diskpeek/info.json').write_text('modified')
    (linked/'link').symlink_to(old)
    assert u.public(adapter,'keep_two')['retention']
    assert first.exists()
    newest=make(5)
    assert not first.exists() and all(x.is_dir() for x in [old,changed,linked,other,newest])
    assert not u.public(adapter,'keep_all')['retention']
    make(6)
    assert other.is_dir()
    print('Retention, opt-out, legacy, changed and linked backup checks OK')
