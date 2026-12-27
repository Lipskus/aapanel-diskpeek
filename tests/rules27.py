"""Policy coverage without deleting any files or contacting Docker."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'diskpeek'/'diskpeek_runtime'))
import wizard as w,operations as ops
paths={
 'apt':'/var/cache/apt/archives/test_1.2_all.deb',
 'web':'/var/cache/nginx/'+'e'*32,
 'temp':'/tmp/apt.conf.abc123',
 'man':'/var/cache/man/cat1/test.1.gz',
 'aptcache':'/var/cache/apt/pkgcache.bin',
 'piphttp':'/root/.cache/pip/http-v2/a/b/c/d/e/'+'f'*56+'.body',
 'metadata':'/root/.cache/composer/repo/example/packages.json',
 'pip':'/root/.cache/pip/wheels/ab/cd/ef/'+'a'*50+'/mine.whl',
 'composer':'/root/.cache/composer/files/vendor/module/'+'a'*40+'.zip',
 'npm':'/root/.npm/_logs/2026-01-01T10_10_10_123Z-debug-0.log',
 'panel':'/www/server/panel/logs/a.log.1.gz',
 'crash':'/var/lib/systemd/coredump/core.svc.0.'+'b'*32+'.1234.1234.zst',
 'logs':'/var/log/nginx/access.log.2.gz',
 'backup':'/www/backup/site/site_example_20260101_003314.tar.gz',
 'dbarchive':'/var/log/mysql/slow.log.3.xz',
 'account':'/home/alice/.npm/_logs/2026-01-01T10_10_10_123Z-debug-0.log'}
assert set(w.ORDER)==set(paths)|{'journal','docker'}
assert set(w.SAFE)==set(list(paths)[:7])
for key,path in paths.items():
 assert w.kind(path)==key and not w.kind(path+'.saved'),key
for path in ['/etc/passwd','/var/log/nginx/access.log','/www/server/data/mysql-bin.000001','/var/lib/docker/volumes/test/data','/var/lib/mysql/db.ibd','/www/wwwroot/x/.env','/tmp/other','/www/server/nginx/objs/test.o','/www/backup/site/manual.zip','/var/log/journal/x/system.journal']:
 assert not w.kind(path),path
row=dict(key='sha256:'+'1'*64,path='demo:1',unique=123,digest=['demo@sha256:'+'2'*64])
image=dict(fullId=row['key'],name=row['path'],refs=0,unique=123,digest=row['digest'])
opts=dict(protectedTags=[])
ops.eligible(row,image,opts)
for changes,tags in [({'refs':v},[]) for v in (1,False,None,-1)]+[({'name':'changed'},[]),({'unique':1},[]),({'digest':[]},[]),({},[row['key']]),({},[row['path']]),({},row['digest'])]:
 try:ops.eligible(row,dict(image,**changes),dict(protectedTags=tags))
 except ValueError:pass
 else:raise AssertionError((changes,tags))
print('All 16 file categories, standard policy, active data and Docker identity checks OK')
