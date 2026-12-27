"""Check the ZIP contract and run installation only in a clean disposable tree."""
import json,os,subprocess,tempfile,zipfile,stat
from pathlib import Path
repo=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as work, zipfile.ZipFile(repo/'dist/diskpeek.zip') as archive:
 root=Path(work)/'diskpeek'
 assert not root.exists() and archive.testzip() is None
 for info in archive.infolist():
  parts=Path(info.filename).parts
  assert parts[0]=='diskpeek' and '..' not in parts
  assert stat.S_ISREG(info.external_attr>>16)
  assert (info.external_attr>>16)&0o777==(0o755 if info.filename=='diskpeek/install.sh' else 0o644)
  entry=Path(archive.extract(info,work))
  entry.chmod((info.external_attr>>16)&0o777)
 package=json.loads((root/'info.json').read_text())
 assert package['name']=='diskpeek' and package['versions']==json.loads((repo/'package.json').read_text())['version']
 assert package['versions'] in (root/'index.html').read_text()
 for operation in ['install','update']:
  subprocess.run(['./install.sh',operation],cwd=root,check=True,timeout=10)
 subprocess.run([os.sys.executable,'-I','-B','-c',"import runpy;runpy.run_path('diskpeek_main.py');runpy.run_path('diskpeek_runtime/engine.py')"],cwd=root,check=True,timeout=10)
 print('Clean extraction, installer, permissions and Python imports OK')
