from pathlib import Path
import subprocess,zipfile
root=Path(__file__).resolve().parent
subprocess.run(['node','src/build.cjs'],cwd=root,check=True)
(root/'dist').mkdir(exist_ok=True)
with zipfile.ZipFile(root/'dist/diskpeek.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted((root/'diskpeek').rglob('*')):
  if p.is_file() and p.suffix in {'.py','.html','.txt','.sh','.json','.png'}:
   data=p.read_bytes()
   if p.suffix=='.py':compile(data,str(p),'exec')
   info=zipfile.ZipInfo(p.relative_to(root).as_posix())
   info.external_attr=(0o100755 if p.name=='install.sh' else 0o100644)<<16
   z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED)
