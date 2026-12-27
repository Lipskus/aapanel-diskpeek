"""Use the previous ZIP's own daily updater and real Linux directory exchange.
GitHub transport, cron paths and root ownership are simulated in a private temp tree.
"""
from pathlib import Path
import tempfile,hashlib,zipfile,importlib.util,os,types,json
def load(path):
 spec=importlib.util.spec_from_file_location(path.stem,path)
 module=importlib.util.module_from_spec(spec)
 spec.loader.exec_module(module)
 return module
with tempfile.TemporaryDirectory() as tmp:
 path=Path(tmp)
 root=path/'diskpeek'
 state=path/'state'
 state.mkdir(mode=0o700)
 with zipfile.ZipFile(Path(os.getenv('DISKPEEK_PREVIOUS','previous'))/'diskpeek.zip') as archive:
  archive.extractall(path)
 rt=root/'diskpeek_runtime'
 old=load(rt/'updates.py')
 common=load(rt/'common.py')
 previous=old.installed()
 old.ROOT=root
 old.CRON=path/'cron'
 old.CRON.write_text(old.MARKER+'\n')
 old.trusted=lambda:None
 adapter=types.SimpleNamespace(c=common,p=lambda name:str(state/name),jobs=lambda:[],ACTIVE=('queued','running'))
 common.write(adapter.p('options.json'),dict(enabled=False,warn=73))
 data=(Path(os.getenv('DISKPEEK_OUT','../dist'))/'diskpeek.zip').read_bytes()
 target=json.loads(zipfile.ZipFile(Path(os.getenv('DISKPEEK_OUT','../dist'))/'diskpeek.zip').read('diskpeek/info.json'))['versions']
 if '-rc.' in target:
  from fixture_release import stable_archive
  data,target=stable_archive(data)
  print('Simulating a later stable release, RC installation tested separately')
 asset=dict(name='diskpeek.zip',browser_download_url='https://github.com/'+old.REPO+'/releases/download/v'+target+'/diskpeek.zip',state='uploaded',digest='sha256:'+hashlib.sha256(data).hexdigest())
 def fetch(url,limit):
  assert url in (old.API,asset['browser_download_url'])
  return data if url!=old.API else json.dumps(dict(tag_name='v'+target,assets=[asset],draft=False,prerelease=False)).encode()
 old.fetch=fetch
 result=old.handle(adapter,'daily')
 assert result['current']==target and not result['error'],result
 assert json.loads((Path(result['backup'])/'info.json').read_text())['versions']==previous
 assert common.read(adapter.p('options.json'))==dict(enabled=False,warn=73)
 new=load(rt/'updates.py')
 new.ROOT=root
 new.CRON=old.CRON
 new.fetch=fetch
 assert new.status(adapter)['mode']=='auto'
 assert new.handle(adapter,'daily')['backup']==result['backup']
 print(previous,'to',target,'daily update, settings, backup and repeat check OK')
