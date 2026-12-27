"""Rebuild in a clean checkout. Compare each uncompressed entry and its permissions."""
import subprocess
import zipfile
from pathlib import Path
import io
root=Path(__file__).resolve().parents[1]
archive=root/'dist/diskpeek.zip'
original=archive.read_bytes()
def entries(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert len(set(z.namelist()))==len(z.filelist)
        return {i.filename:(i.external_attr,z.read(i)) for i in z.filelist}
try:
    subprocess.run(['npm','run','build'],cwd=root,check=True)
    before,after=entries(original),entries(archive.read_bytes())
    changed=[p for p in set(before)|set(after) if before.get(p)!=after.get(p)]
    if changed:raise RuntimeError('Package differs from source build: '+str(changed))
finally:
    archive.write_bytes(original)
print('Packaged UI, runtime and permissions match the build')
