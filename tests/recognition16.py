import os,zipfile,types,tempfile,sys,json
from pathlib import Path
base=Path(os.environ['DISKPEEK_OUT'])
with zipfile.ZipFile(base/'diskpeek.zip') as ar:
 m=types.ModuleType('identity')
 exec(ar.read('diskpeek/diskpeek_runtime/identity.py'),m.__dict__)
def item(i,tag=None,size=100000000,created=10000,refs=0,labels=None,repo=None):
 return dict(fullId='sha256:'+str(i)*64,name=tag or 'Untagged',size=size,refs=refs,created=created,digest=[repo+'@sha256:'+'1'*64] if repo else [],labels=labels or {})
def resolve(*rows,prior=None):
 m.identify(rows,prior or {})
 return rows[0]['hint']
assert resolve(item(1))['level']=='unknown'
assert resolve(item(1,repo='ghcr.io/requarks/wiki'))['app']=='ghcr.io/requarks/wiki'
assert resolve(item(1,labels={'org.opencontainers.image.title':'NetBird'}))['app']=='NetBird'
assert resolve(item(1,labels={'com.docker.compose.service':'dashboard'}))['app']=='dashboard'
assert resolve(item(1),item(2,'other:new',created=9000,refs=1))['level']=='unknown'
assert resolve(item(1),item(2,'other:new',created=20000,refs=1),item(3,'second:v1',created=20000,refs=1))['level']=='unknown'
assert resolve(item(1),prior={item(1)['fullId']:'example/web:old'})['level']=='history'
assert resolve(item(1,labels={'org.opencontainers.image.source':'https://user:pass@github.com/org/demo?token=test'}))['level']=='unknown'
old=[item(1,size=1034050901),item(2,size=330789066),item(3,size=211148639)]
new=[item(4,'ghcr.io/requarks/wiki:latest',1031891445,20000,1),item(5,'netbirdio/netbird-server:latest',331483780,20000,1),item(6,'netbirdio/dashboard:latest',211149120,20000,1)]
m.identify(old+new,{})
print([x['hint'] for x in old])
assert [x['hint']['app'] for x in old]==['ghcr.io/requarks/wiki','netbirdio/netbird-server','netbirdio/dashboard']
assert all(x['hint']['level']=='weak' for x in old)
print('Image recognition OK')
